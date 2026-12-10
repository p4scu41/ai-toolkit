#!/usr/bin/env bash
# Poll a GitHub or GitLab project's pull/merge requests and exit with one event per line as soon
# as anything happens. Plain bash + git + jq + gh (GitHub) or glab (GitLab): any agent, or a
# person, can run it and act on its output. "PR" below means a GitHub PR or a GitLab MR.
#
# Events:
#   NEW <n>                    an open, non-draft PR with a watched label, not in .seen
#   NEW <n> draft              an open draft PR (any label) that requests the reviewer's review, not in .seen
#   MERGED <n> <state>         a tracked PR was merged or closed, not in .closed
#   CHANGED <n> <sha>          a tracked PR has its own new commits after its baseline (last line for it
#                              in .rereviewed; on GitHub, else the reviewer's last review commit), and the
#                              newest commit is at least --settle old
#   REPORT <n> <file>          a report listed in .pending exists and has not changed for 60s
#   CIDONE <n> <sha> <file>    every CI job named in the .awaitci line has finished at <sha>
#   WATCH TIMEOUT              --hours passed without events: run it again
#
# Usage (run from anywhere inside the project's git checkout):
#   watch-prs.sh [--labels a,b] [--every 5m] [--settle 5m] [--hours 8] [--dir DIR]
#                [--forge github|gitlab] [--host HOST] [--repo OWNER/REPO|GROUP/PROJECT] [--reviewer LOGIN]
# Durations accept 300, 300s, 5m or 1h.
# Defaults:
#   --dir       watcher state directory, default <git toplevel>/.context/reviews
#   --forge     from the origin remote: github.com is GitHub, any other host is GitLab
#   --host      the origin remote's host (GitLab only)
#   --repo      the origin remote's path
#   --reviewer  the authenticated gh/glab user
#   --labels    the last value saved in <dir>/.labels (none: only review-requested drafts)
#   --every 5m, --settle 5m, --hours 8
#
# State files in <dir>:
#   .labels      watched labels, comma-separated (written when --labels is given)
#   .seen        PR numbers to track (one per line)
#   .closed      merged/closed PRs already handled
#   .drafts      draft PRs reviewed on request; CHANGED still fires for them while they stay drafts
#   .rereviewed  "<n> <sha>" heads already reviewed or sent to a re-review (last line per PR wins)
#   .pending     "<report-file> <n>" reports to wait for
#   .awaitci     "<n> <sha> <report-file> <job>|<job>" approvals waiting for the PR's own test jobs
set -u

secs() { case "$1" in *h) echo $(( ${1%h} * 3600 )) ;; *m) echo $(( ${1%m} * 60 )) ;; *s) echo "${1%s}" ;; *) echo "$1" ;; esac; }

DIR=""; FORGE=""; HOST=""; REPO=""; ME=""; LABELS=""; LABELS_SET=0; INTERVAL=300; SETTLE=300; HOURS=8
while [ $# -gt 0 ]; do
  case "$1" in
    --dir) DIR=$2; shift 2 ;;
    --forge) FORGE=$2; shift 2 ;;
    --host) HOST=$2; shift 2 ;;
    --repo) REPO=$2; shift 2 ;;
    --reviewer) ME=$2; shift 2 ;;
    --labels) LABELS=$2; LABELS_SET=1; shift 2 ;;
    --every|--interval) INTERVAL=$(secs "$2"); shift 2 ;;
    --settle) SETTLE=$(secs "$2"); shift 2 ;;
    --hours) HOURS=$2; shift 2 ;;
    -h|--help) sed -n '2,37p' "$0"; exit 0 ;;
    *) echo "unknown option: $1" >&2; exit 2 ;;
  esac
done

TOP=$(git rev-parse --show-toplevel 2>/dev/null) || { echo "run inside the project's git checkout" >&2; exit 1; }
cd "$TOP" || exit 1
[ -n "$DIR" ] || DIR="$TOP/.context/reviews"

# Parse the origin remote: git@host:path.git, ssh://git@host/path.git or https://host/path.git
url=$(git remote get-url origin 2>/dev/null || true)
r_host=$(echo "$url" | sed -E 's#^[a-z+]+://([^@/]+@)?##; s#^[^@]+@##; s#[:/].*$##')
r_path=$(echo "$url" | sed -E 's#^[a-z+]+://[^/]+/##; s#^[^@]+@[^:]+:##; s#\.git$##')
[ -n "$FORGE" ] || { [ "$r_host" = "github.com" ] && FORGE=github || FORGE=gitlab; }
[ -n "$REPO" ] || REPO=$r_path
[ -n "$HOST" ] || HOST=$r_host
# git can fetch PR heads from origin only when origin is the same project.
SAME_REMOTE=0; [ "$REPO" = "$r_path" ] && SAME_REMOTE=1

if [ "$FORGE" = "github" ]; then
  api() { gh api "$@"; }
  [ -n "$ME" ] || ME=$(api user --jq .login) || { echo "cannot detect the gh user" >&2; exit 1; }
  BASE=$(api "repos/$REPO" --jq .default_branch 2>/dev/null)
else
  P=$(jq -rn --arg p "$REPO" '$p|@uri')
  api() { glab api --hostname "$HOST" "$@"; }
  [ -n "$ME" ] || ME=$(api user | jq -r .username) || { echo "cannot detect the glab user" >&2; exit 1; }
  BASE=$(api "projects/$P" | jq -r .default_branch 2>/dev/null)
fi
[ -n "${BASE:-}" ] || BASE=main

d=$DIR
mkdir -p "$d"
touch "$d/.seen" "$d/.closed" "$d/.rereviewed" "$d/.pending" "$d/.awaitci" "$d/.drafts" "$d/.labels"
if [ $LABELS_SET -eq 1 ]; then printf '%s\n' "$LABELS" > "$d/.labels"; else LABELS=$(head -1 "$d/.labels"); fi

mtime() { stat -f %m "$1" 2>/dev/null || stat -c %Y "$1"; }
report_path() {
  case "$1" in
    .context/*) printf '%s/%s\n' "$TOP" "$1" ;;
    *) printf '%s/%s\n' "$d" "$1" ;;
  esac
}
add() { case "$events" in *"$1"$'\n'*) ;; *) events+="$1"$'\n' ;; esac; }

# --- forge adapters -------------------------------------------------------------------------
labeled_ready() { # $1 label -> open non-draft numbers
  if [ "$FORGE" = github ]; then
    gh pr list -R "$REPO" --label "$1" --state open --limit 100 --json number,isDraft --jq '.[]|select(.isDraft==false)|.number'
  else
    api "projects/$P/merge_requests?state=opened&per_page=100&labels=$(jq -rn --arg l "$1" '$l|@uri')" | jq -r '.[]|select(.draft|not)|.iid'
  fi
}
requested_drafts() {
  if [ "$FORGE" = github ]; then
    gh pr list -R "$REPO" --state open --draft --search "review-requested:$ME" --limit 100 --json number --jq '.[].number'
  else
    api "projects/$P/merge_requests?state=opened&per_page=100&reviewer_username=$ME" | jq -r '.[]|select(.draft)|.iid'
  fi
}
pr_info() { # $1 n -> "<OPEN|MERGED|CLOSED> <draft true|false> <head sha>"
  if [ "$FORGE" = github ]; then
    gh pr view "$1" -R "$REPO" --json state,isDraft,headRefOid --jq '"\(.state) \(.isDraft) \(.headRefOid)"'
  else
    api "projects/$P/merge_requests/$1" | jq -r '"\(if .state=="opened" then "OPEN" else (.state|ascii_upcase) end) \(.draft) \(.sha)"'
  fi
}
last_review_sha() { # GitHub only: the reviewer's last review commit
  [ "$FORGE" = github ] && api "repos/$REPO/pulls/$1/reviews?per_page=100" --jq "[.[]|select(.user.login==\"$ME\")]|last|.commit_id // empty"
}
own_commits_since() { # $1 n, $2 head, $3 base -> "<count> <newest commit unix time>"
  if [ "$FORGE" = github ] && [ $SAME_REMOTE -eq 1 ]; then
    git fetch -q origin "$BASE" "pull/$1/head" 2>/dev/null || return 1
    git cat-file -e "$3^{commit}" 2>/dev/null || git fetch -q origin "$3" 2>/dev/null
    # Only the PR's own commits: no merge commits, nothing already on the default branch.
    echo "$(git rev-list --no-merges "$2" --not "$3" "origin/$BASE" 2>/dev/null | wc -l | tr -d ' ') $(git log -1 --format=%ct "$2" 2>/dev/null || echo 0)"
  elif [ "$FORGE" = github ]; then
    api "repos/$REPO/pulls/$1/commits?per_page=100" | jq -r --arg b "$3" '
      (map(.sha)|index($b)) as $i | (if $i==null then . else .[$i+1:] end) | map(select(.parents|length==1)) |
      "\(length) \((last.commit.committer.date // "1970-01-01T00:00:00Z")|sub("\\.[0-9]+";"")|fromdateiso8601)"'
  else
    # The MR's commits API lists only the MR's own commits, newest first.
    api "projects/$P/merge_requests/$1/commits?per_page=100" | jq -r --arg b "$3" '
      (map(.id)|index($b)) as $i | (if $i==null then . else .[:$i] end) | map(select(.parent_ids|length==1)) |
      # committed_date has an offset (2026-12-07T14:05:25.000-05:00): convert it to UTC by hand.
      ((first.committed_date // "1970-01-01T00:00:00Z")|sub("\\.[0-9]+";"")) as $t |
      (($t[0:19]+"Z")|fromdateiso8601) as $local |
      (if ($t|length) > 19 and $t[19:20] != "Z"
        then (if $t[19:20]=="-" then -1 else 1 end) * (($t[20:22]|tonumber)*3600 + ($t[23:25]|tonumber)*60)
        else 0 end) as $off |
      "\(length) \($local - $off)"'
  fi
}
jobs_pending() { # $1 sha, $2 "job|job" -> count still running, or -1 when none of the jobs exist yet
  if [ "$FORGE" = github ]; then
    api "repos/$REPO/commits/$1/check-runs?per_page=100" | jq --arg j "$2" \
      '[.check_runs[]|select(.name as $x|($j|split("|"))|index($x))]|if length==0 then -1 else ([.[]|select(.status!="completed")]|length) end'
  else
    pid=$(api "projects/$P/pipelines?sha=$1&per_page=1" | jq -r '.[0].id // empty'); [ -n "$pid" ] || { echo -1; return; }
    api "projects/$P/pipelines/$pid/jobs?per_page=100&include_retried=false" | jq --arg j "$2" \
      '[.[]|select(.name as $x|($j|split("|"))|index($x))]|if length==0 then -1 else ([.[]|select(.status|IN("success","failed","canceled","skipped","manual")|not)]|length) end'
  fi
}
# ---------------------------------------------------------------------------------------------

end=$(( $(date +%s) + HOURS * 3600 ))
while [ "$(date +%s)" -lt $end ]; do
  events=""

  IFS=',' read -r -a labels <<<"$LABELS"
  for lb in ${labels[@]+"${labels[@]}"}; do
    lb=$(echo "$lb" | xargs); [ -n "$lb" ] || continue
    for n in $(labeled_ready "$lb" 2>/dev/null); do grep -qx "$n" "$d/.seen" || add "NEW $n"; done
  done
  for n in $(requested_drafts 2>/dev/null); do grep -qx "$n" "$d/.seen" || add "NEW $n draft"; done

  for n in $(sort -u "$d/.seen"); do
    read -r st draft head <<<"$(pr_info "$n" 2>/dev/null)"
    [ -n "${st:-}" ] || continue
    if [ "$st" != "OPEN" ]; then grep -qx "$n" "$d/.closed" || add "MERGED $n $st"; continue; fi
    if [ "$draft" = "true" ] && ! grep -qx "$n" "$d/.drafts"; then continue; fi
    base=$(awk -v n="$n" '$1==n{s=$2} END{print s}' "$d/.rereviewed")
    [ -n "$base" ] || base=$(last_review_sha "$n" 2>/dev/null)
    { [ -z "$base" ] || [ "$base" = "$head" ]; } && continue
    read -r real last <<<"$(own_commits_since "$n" "$head" "$base" 2>/dev/null)"
    [ "${real:-0}" -gt 0 ] || continue
    [ $(( $(date +%s) - ${last:-0} )) -ge "$SETTLE" ] && add "CHANGED $n $head"
  done

  while read -r f n; do
    [ -n "${f:-}" ] || continue
    path=$(report_path "$f")
    [ -s "$path" ] && [ $(( $(date +%s) - $(mtime "$path") )) -ge 60 ] && add "REPORT $n $f"
  done < "$d/.pending"

  while read -r n sha f jobs; do
    [ -n "${n:-}" ] || continue
    [ "$(jobs_pending "$sha" "${jobs:-}" 2>/dev/null)" = "0" ] && add "CIDONE $n $sha $f"
  done < "$d/.awaitci"

  [ -n "$events" ] && { printf "%s" "$events"; exit 0; }
  sleep "$INTERVAL"
done
echo "WATCH TIMEOUT after ${HOURS}h, no events; run it again"
