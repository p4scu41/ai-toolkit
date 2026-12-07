#!/bin/zsh
# Poll GitHub PRs every 5 minutes. Exit with one event per line as soon as anything happens:
#   NEW <pr>                   a PR with $LABEL became ready (open, not a draft) and is not in .seen
#   NEW <pr> draft             a draft PR (any label) requests $ME's review and is not in .seen
#   MERGED <pr> <state>        a tracked PR was merged or closed and is not in .closed
#   CHANGED <pr> <sha>         a tracked open, non-draft PR has its own new commits after its
#                              baseline (last line in .rereviewed, else $ME's last review commit),
#                              and the newest commit is at least 5 minutes old (pushes settled)
#   REPORT <pr> <file>         a report listed in .pending exists and has not changed for 60s
#   CIDONE <pr> <sha> <file>   every check run named in .awaitci (the PR's own test jobs) has completed at <sha>
#   WATCH TIMEOUT ...          8 hours without events: start the watch again
#
# Usage: watch-prs.sh <review-dir> <owner/repo> <label[,label...]> <reviewer-login> <checkout-dir>
# State files in <review-dir>:
#   .seen        PR numbers to track (one per line)
#   .closed      merged/closed PRs already handled
#   .drafts      draft PRs reviewed on request; CHANGED still fires for them while they stay drafts
#   .rereviewed  "<pr> <sha>" heads already sent to a re-review (last line per PR wins)
#   .pending     "<report-file> <pr>" reports to wait for
#   .awaitci     "<pr> <sha> <report-file> <job>|<job>" approvals waiting for the PR's own test jobs
d=${1:?review dir}; R=${2:?owner/repo}; LABEL=${3:?label}; ME=${4:?reviewer login}; CO=${5:?checkout dir}
touch $d/.seen $d/.closed $d/.rereviewed $d/.pending $d/.awaitci $d/.drafts
cd "$CO" || exit 1
end=$((SECONDS+28800))
until [ $SECONDS -ge $end ]; do
  events=""
  # $LABEL may list several labels, comma-separated: a PR with any of them counts.
  for lb in ${(s:,:)LABEL}; do
    for n in $(gh pr list -R $R --label "$lb" --state open --limit 100 --json number,isDraft --jq '.[]|select(.isDraft==false)|.number' 2>/dev/null); do
      grep -qx "$n" $d/.seen || [[ "$events" == *"NEW $n"$'\n'* ]] || events+="NEW $n"$'\n'
    done
  done
  # Draft PRs (any label) that explicitly request $ME's review.
  for n in $(gh pr list -R $R --state open --draft --search "review-requested:$ME" --limit 100 --json number --jq '.[].number' 2>/dev/null); do
    grep -qx "$n" $d/.seen || events+="NEW $n draft"$'\n'
  done
  for n in $(sort -u $d/.seen); do
    info=$(gh pr view $n -R $R --json state,isDraft,headRefOid 2>/dev/null) || continue
    st=$(jq -r .state <<<"$info")
    if [ "$st" != "OPEN" ]; then grep -qx "$n" $d/.closed || events+="MERGED $n $st"$'\n'; continue; fi
    [ "$(jq -r .isDraft <<<"$info")" = "true" ] && ! grep -qx "$n" $d/.drafts && continue
    head=$(jq -r .headRefOid <<<"$info")
    base=$(awk -v n=$n '$1==n{s=$2} END{print s}' $d/.rereviewed)
    [ -z "$base" ] && base=$(gh api "repos/$R/pulls/$n/reviews?per_page=100" --jq "[.[]|select(.user.login==\"$ME\")]|last|.commit_id // empty" 2>/dev/null)
    [ -z "$base" ] || [ "$base" = "$head" ] && continue
    # Count only the PR's own commits: no merge commits, nothing already on main.
    git fetch -q origin main "pull/$n/head" 2>/dev/null || continue
    git cat-file -e "$base^{commit}" 2>/dev/null || git fetch -q origin "$base" 2>/dev/null
    real=$(git rev-list --no-merges "$head" --not "$base" origin/main 2>/dev/null | wc -l | tr -d ' ')
    [ "${real:-0}" -gt 0 ] || continue
    last=$(git log -1 --format=%ct "$head" 2>/dev/null || echo 0)
    [ $(( $(date +%s) - last )) -ge 300 ] && events+="CHANGED $n $head"$'\n'
  done
  while read -r f n; do
    [ -n "$f" ] && [ -s "$d/$f" ] && [ $(( $(date +%s) - $(stat -f %m "$d/$f") )) -ge 60 ] && events+="REPORT $n $f"$'\n'
  done < $d/.pending
  while read -r n sha f jobs; do
    [ -z "$n" ] && continue
    # Wait only for the named check runs (the jobs holding the PR's own tests), e.g. "tests (Listings)|tests (Support)".
    pend=$(gh api "repos/$R/commits/$sha/check-runs?per_page=100" 2>/dev/null | jq --arg j "$jobs" \
      '[.check_runs[]|select(.name as $x|($j|split("|"))|index($x))]|if length==0 then -1 else ([.[]|select(.status!="completed")]|length) end' 2>/dev/null)
    [ "$pend" = "0" ] && events+="CIDONE $n $sha $f"$'\n'
  done < $d/.awaitci
  [ -n "$events" ] && { printf "%s" "$events"; exit 0; }
  sleep 300
done
echo "WATCH TIMEOUT after 8h, no events; re-arm"
