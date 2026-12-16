#!/usr/bin/env bash
# Poll a GitHub or GitLab project's pull/merge requests and exit with one event per line as soon
# as anything happens. Plain bash + git + jq + gh (GitHub) or glab (GitLab): any agent, or a
# person, can run it and act on its output. "PR" below means a GitHub PR or a GitLab MR.
#
# Events:
#   NEW <n> [requested|draft]   an eligible open PR matching a label, review request or watched author
#   MERGED <n> <state>         a tracked PR was merged or closed, not in .closed
#   CHANGED <n> <sha>          a tracked PR has its own new commits and has settled
#   REPORT <n> <file>          a pending report has not changed for 60s
#   CIDONE <n> <sha> <file>    every named CI job has finished at <sha>
#   WATCH TIMEOUT              --hours passed without events: run it again
#
# Usage:
#   watch-prs.sh [--labels a,b] [--authors alice,bob] [--include-draft]
#                [--every 5m] [--settle 5m] [--hours 8] [--dir DIR] [--repo URL|PATH]
#   --dir            checkout root or custom watcher state directory
#   --repo           project URL, or a path on the checkout's origin host
#   --labels         watched labels, default the last value saved in .labels
#   --authors        also watch PRs by these comma-separated forge usernames
#   --include-draft  include open drafts in addition to ready PRs
#   --every 5m       poll interval (also accepts --interval)
#   --settle 5m      minimum commit age for CHANGED
#   --hours 8        exit after this long without events
# Durations accept 300, 300s, 5m or 1h. Review requests are for the authenticated user.
#
set -u
set -o pipefail

die() { echo "$*" >&2; exit 2; }
secs() {
  local amount=${1%[hms]}
  [[ "$amount" =~ ^[0-9]+$ ]] || die "invalid duration: $1"
  case "$1" in
    *h) echo "$((10#$amount * 3600))" ;;
    *m) echo "$((10#$amount * 60))" ;;
    *) echo "$((10#$amount))" ;;
  esac
}

DIR=""; REPO=""; AUTHORS=""; INCLUDE_DRAFT=false; LABELS=""; LABELS_SET=0
INTERVAL=300; SETTLE=300; HOURS=8
while [ $# -gt 0 ]; do
  case "$1" in
    --dir|--repo|--authors|--labels|--every|--interval|--settle|--hours)
      [ $# -ge 2 ] && [[ "$2" != --* ]] || die "missing value for $1" ;;
  esac
  case "$1" in
    --dir) DIR=$2; shift 2 ;;
    --repo) REPO=$2; shift 2 ;;
    --authors) AUTHORS=$2; shift 2 ;;
    --include-draft) INCLUDE_DRAFT=true; shift ;;
    --labels) LABELS=$2; LABELS_SET=1; shift 2 ;;
    --every|--interval) INTERVAL=$(secs "$2") || exit $?; shift 2 ;;
    --settle) SETTLE=$(secs "$2") || exit $?; shift 2 ;;
    --hours) [[ "$2" =~ ^[0-9]+$ ]] || die "invalid hours: $2"; HOURS=$((10#$2)); shift 2 ;;
    -h|--help) sed -n '2,/^set -u/{ /^set -u/d; s/^# \{0,1\}//; p; }' "$0"; exit 0 ;;
    *) die "unknown option: $1" ;;
  esac
done

# An existing directory inside a checkout selects that checkout. The checkout root
# selects the default state path; any other --dir value is an explicit state path.
if [ -n "$DIR" ]; then
  case "$DIR" in /*) ;; *) DIR="$PWD/$DIR" ;; esac
fi
probe=${DIR:-$PWD}
while [ ! -d "$probe" ]; do probe=$(dirname "$probe"); done
TOP=$(git -C "$probe" rev-parse --show-toplevel 2>/dev/null ||
  git rev-parse --show-toplevel 2>/dev/null) || die "run inside a git checkout or pass its path with --dir"
TOP=$(cd "$TOP" && pwd -P) || exit 1
if [ -d "$DIR" ] && [ "$(cd "$DIR" && pwd -P)" = "$TOP" ]; then DIR=""; fi
cd "$TOP" || exit 1

# Both the origin and an explicit URL can supply a host. A bare project path
# inherits origin's host; compare both host and path before using local refs.
parse_remote() {
  local remote=${1%/}
  if [[ "$remote" =~ ^(https?|ssh|git)://([^/@]+@)?([^/]+)/(.+)$ ]]; then
    remote_host=${BASH_REMATCH[3]}
    remote_path=${BASH_REMATCH[4]}
  elif [[ "$remote" =~ ^([^/@]+@)?([^/:]+):(.+)$ ]]; then
    remote_host=${BASH_REMATCH[2]}
    remote_path=${BASH_REMATCH[3]}
  else
    return 1
  fi
  remote_host=$(printf '%s' "$remote_host" | tr '[:upper:]' '[:lower:]')
  remote_path=${remote_path%.git}
}
origin_host=""; origin_repo=""
if parse_remote "$(git remote get-url origin 2>/dev/null)"; then
  origin_host=$remote_host
  origin_repo=$remote_path
fi
HOST=$origin_host
if [ -z "$REPO" ]; then
  REPO=$origin_repo
elif parse_remote "$REPO"; then
  HOST=$remote_host
  REPO=$remote_path
fi
[[ "$HOST" =~ ^[a-z0-9.-]+(:[0-9]+)?$ ]] || die "cannot infer the forge host; pass a project URL with --repo"
[[ "$REPO" =~ ^[a-zA-Z0-9_.-]+(/[a-zA-Z0-9_.-]+)+$ ]] &&
  [[ ! "/$REPO/" =~ /\.\.?/ ]] || die "invalid repository path: $REPO"

SAME_REMOTE=0
if [ "$HOST" = "$origin_host" ] && [ "$REPO" = "$origin_repo" ]; then SAME_REMOTE=1; fi
if [ "$HOST" = github.com ]; then
  [[ "$REPO" != */*/* ]] || die "GitHub repositories must use owner/repo"
  FORGE=github
  api() { gh api --hostname "$HOST" "$@"; }
  ME=$(api user --jq .login) || die "cannot detect the authenticated GitHub user"
else
  FORGE=gitlab
  P=$(jq -rn --arg p "$REPO" '$p|@uri')
  api() { glab api --hostname "$HOST" "$@"; }
  ME=$(api user | jq -er '.username | strings | select(length > 0)') ||
    die "cannot detect the authenticated GitLab user on $HOST"
fi
[ -n "$ME" ] && [ "$ME" != null ] || die "cannot detect the authenticated user on $HOST"

legacy_dir=""
if [ -z "$DIR" ]; then
  DIR="$TOP/.context/review-loop"
  legacy_dir="$TOP/.context/reviews"
  if [ "$SAME_REMOTE" -eq 0 ]; then
    repo_dir=$(jq -rn --arg repo "$HOST/$REPO" '$repo|@uri') || exit 1
    DIR="$DIR/$repo_dir"
    legacy_dir="$legacy_dir/$repo_dir"
  fi
fi
d=$DIR
state_files=(.seen .closed .rereviewed .pending .awaitci .labels)

migrate_legacy_state() {
  local file copied found=false marker="$d/.legacy-import-in-progress"
  [ -n "$legacy_dir" ] && [ -d "$legacy_dir" ] || return 0
  for file in "${state_files[@]}"; do
    [ -e "$d/$file" ] && [ ! -f "$marker" ] && return 0
    [ ! -L "$legacy_dir/$file" ] && [ -f "$legacy_dir/$file" ] && found=true
  done
  [ "$found" = true ] || return 0
  touch "$marker" || return 1
  for file in "${state_files[@]}"; do
    [ -f "$legacy_dir/$file" ] && [ ! -L "$legacy_dir/$file" ] && [ ! -e "$d/$file" ] || continue
    copied=$(mktemp "$d/.legacy-state.XXXXXX") || return 1
    case "$file" in
      .pending|.awaitci)
        # Retain the legacy report location while leaving the job list and spacing intact.
        if ! awk -v prefix="${legacy_dir#"$TOP/"}/" -v state="$file" '
          /^[[:space:]]*$/ { print; next }
          {
            path = (state == ".pending" ? $1 : $3)
            if (path != "" && index(path, "/") == 0) {
              if (state == ".awaitci") {
                match($0, /^[[:space:]]*[^[:space:]]+[[:space:]]+[^[:space:]]+[[:space:]]+/)
              } else {
                match($0, /^[[:space:]]*/)
              }
              $0 = substr($0, 1, RLENGTH) prefix substr($0, RLENGTH + 1)
            }
            print
          }' "$legacy_dir/$file" > "$copied"; then
          rm -f "$copied"
          return 1
        fi ;;
      *)
        if ! cat "$legacy_dir/$file" > "$copied"; then
          rm -f "$copied"
          return 1
        fi ;;
    esac
    if ! ln "$copied" "$d/$file" 2>/dev/null && [ ! -e "$d/$file" ]; then
      rm -f "$copied"
      return 1
    fi
    rm -f "$copied" || return 1
  done
  rm -f "$marker"
}

mkdir -p "$d" && migrate_legacy_state || die "cannot initialize watcher state in $d"
for file in "${state_files[@]}"; do
  [ -e "$d/$file" ] || touch "$d/$file" || exit 1
done
if [ $LABELS_SET -eq 1 ]; then
  printf '%s\n' "$LABELS" > "$d/.labels" || exit 1
else
  LABELS=$(head -1 "$d/.labels")
fi

mtime() { stat -f %m "$1" 2>/dev/null || stat -c %Y "$1"; }
report_path() {
  case "$1" in
    .context/*) printf '%s/%s\n' "$TOP" "$1" ;;
    *) printf '%s/%s\n' "$d" "$1" ;;
  esac
}
add() { case $'\n'"$events" in *$'\n'"$1"$'\n'*) ;; *) events+="$1"$'\n' ;; esac; }

# --- forge adapters -------------------------------------------------------------------------
eligible_rows() {
  jq -r --arg me "$ME" --argjson drafts "$INCLUDE_DRAFT" '
    .[]
    | (.author.login // .author.username // "" | ascii_downcase) as $author
    | (.isDraft or .draft or .work_in_progress) as $draft
    | select($author != "" and $author != ($me | ascii_downcase))
    | select($draft == false or $drafts)
    | "\(.number // .iid) \($draft)"'
}
open_candidates() { # $1: requested, labeled or authored; $2: label or author
  local filter value
  if [ "$FORGE" = github ]; then
    case "$1" in
      requested) filter=--search; value="review-requested:$ME" ;;
      labeled) filter=--label; value=$2 ;;
      authored) filter=--author; value=$2 ;;
    esac
    gh pr list -R "$HOST/$REPO" --state open --limit 100 "$filter" "$value" --json number,isDraft,author
  else
    case "$1" in
      requested) filter=reviewer_username; value=$ME ;;
      labeled) filter=labels; value=$2 ;;
      authored) filter=author_username; value=$2 ;;
    esac
    value=$(jq -rn --arg v "$value" '$v|@uri')
    api "projects/$P/merge_requests?state=opened&per_page=100&$filter=$value"
  fi | eligible_rows
}
pr_info() { # $1 n -> "<OPEN|MERGED|CLOSED> <head sha> <eligible> [target sha]"
  local raw state head eligible target
  if [ "$FORGE" = github ]; then
    raw=$(gh pr view "$1" -R "$HOST/$REPO" --json number,state,isDraft,headRefOid,baseRefOid,author) || return 1
  else
    raw=$(api "projects/$P/merge_requests/$1") || return 1
  fi
  read -r state head target <<<"$(jq -r '"\(if .state=="opened" then "OPEN" else (.state|ascii_upcase) end) \(.headRefOid // .sha) \(.baseRefOid // "")"' <<<"$raw")"
  eligible=$(jq -c '[.]' <<<"$raw" | eligible_rows) || return 1
  if [ -n "$eligible" ]; then eligible=true; else eligible=false; fi
  printf '%s %s %s %s\n' "$state" "$head" "$eligible" "$target"
}
last_review_sha() { # GitHub only: the authenticated user's last submitted review commit
  [ "$FORGE" = github ] && api "repos/$REPO/pulls/$1/reviews?per_page=100" --jq     "[.[]|select(.user.login==\"$ME\" and .state!=\"PENDING\")]|last|.commit_id // empty"
}
own_commits_since() { # $1 n, $2 head, $3 last review, $4 target -> "<count> <newest commit unix time>"
  if [ "$FORGE" = github ] && [ "$SAME_REMOTE" -eq 1 ] && [ -n "$4" ] &&
    { git cat-file -e "$2^{commit}" 2>/dev/null || git fetch -q origin "refs/pull/$1/head" 2>/dev/null; } &&
    { git cat-file -e "$3^{commit}" 2>/dev/null || git fetch -q origin "$3" 2>/dev/null; } &&
    { git cat-file -e "$4^{commit}" 2>/dev/null || git fetch -q origin "$4" 2>/dev/null; }; then
    local count
    count=$(git rev-list --count --no-merges "$2" --not "$3" "$4" 2>/dev/null) || return 1
    echo "$count $(git log -1 --format=%ct "$2" 2>/dev/null || echo 0)"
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
ci_jobs() { # $1 sha -> stream of {name, done} for the revision's jobs
  local pid
  if [ "$FORGE" = github ]; then
    api "repos/$REPO/commits/$1/check-runs?per_page=100" --paginate |
      jq -c '.check_runs[] | {name, done: (.status == "completed")}'
  else
    pid=$(api "projects/$P/pipelines?sha=$1&per_page=1" | jq -r '.[0].id // empty') || return 1
    [ -n "$pid" ] || return 1
    api "projects/$P/pipelines/$pid/jobs?per_page=100&include_retried=false" --paginate |
      jq -c '.[] | {name, done: (.status | IN("success", "failed", "canceled", "skipped", "manual"))}'
  fi
}
ci_finished() { # $1 sha, $2 "job|job"
  [ -n "$2" ] || return 1
  ci_jobs "$1" | jq -es --arg names "$2" '
    group_by(.name) | map({key: .[0].name, value: all(.[]; .done)}) | from_entries
    | . as $finished | all(($names | split("|"))[]; $finished[.] == true)' >/dev/null
}
# ---------------------------------------------------------------------------------------------

discover() {
  local kind=$1 rows n draft base event
  rows=$(open_candidates "$@") || return 1
  while read -r n draft; do
    [ -n "$n" ] && ! grep -qx "$n" "$d/.seen" || continue
    case $'\n'"$events" in
      *$'\n'"NEW $n"$'\n'*|*$'\n'"NEW $n "*$'\n'*) continue ;;
    esac
    if [ "$kind" = requested ] && [ "$FORGE" = github ]; then
      base=$(last_review_sha "$n") || return 1
      if [ -n "$base" ]; then
        printf '%s %s\n' "$n" "$base" >> "$d/.rereviewed" || return 1
        printf '%s\n' "$n" >> "$d/.seen" || return 1
        continue
      fi
    fi
    event="NEW $n"
    if [ "$draft" = true ]; then event+=" draft"
    elif [ "$kind" = requested ]; then event+=" requested"; fi
    add "$event"
  done <<<"$rows"
}

discover_list() {
  local kind=$1 value values seen=$'\n'
  IFS=',' read -r -a values <<<"$2"
  for value in ${values[@]+"${values[@]}"}; do
    value=${value#"${value%%[![:space:]]*}"}
    value=${value%"${value##*[![:space:]]}"}
    [ -n "$value" ] || continue
    case "$seen" in *$'\n'"$value"$'\n'*) continue ;; esac
    seen+="$value"$'\n'
    discover "$kind" "$value" || return 1
  done
}

end=$(( $(date +%s) + HOURS * 3600 ))
while [ "$(date +%s)" -lt $end ]; do
  events=""

  # Requests take precedence when a PR also matches a label or a watched author.
  discover requested || exit 1
  discover_list labeled "$LABELS" || exit 1
  discover_list authored "$AUTHORS" || exit 1

  for n in $(sort -u "$d/.seen"); do
    read -r st head eligible target <<<"$(pr_info "$n" 2>/dev/null)"
    [ -n "${st:-}" ] || continue
    if [ "$st" != "OPEN" ]; then grep -qx "$n" "$d/.closed" || add "MERGED $n $st"; continue; fi
    [ "$eligible" = true ] || continue
    base=$(awk -v n="$n" '$1==n{s=$2} END{print s}' "$d/.rereviewed")
    [ -n "$base" ] || base=$(last_review_sha "$n" 2>/dev/null)
    { [ -z "$base" ] || [ "$base" = "$head" ]; } && continue
    read -r real last <<<"$(own_commits_since "$n" "$head" "$base" "$target" 2>/dev/null)"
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
    ci_finished "$sha" "${jobs:-}" 2>/dev/null && add "CIDONE $n $sha $f"
  done < "$d/.awaitci"

  [ -n "$events" ] && { printf "%s" "$events"; exit 0; }
  sleep "$INTERVAL"
done
echo "WATCH TIMEOUT after ${HOURS}h, no events; run it again"
