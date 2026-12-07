# Posting a review

You, not the review agent, post the review. The agent's verdict is advice only: the rule below decides.

## The rule

1. List every finding in the report that is still open: new findings, plus earlier findings marked Not fixed or Partly fixed.
2. A finding is **blocking** if it is `[P1 - Critical]` at any likelihood, or `[P2 - High]` with Likelihood High. Confirmed counts as High.
3. A finding that another related PR or a tracked ticket already fixes or plans is not blocking here, unless this PR makes it worse or must not merge without that fix. The labeled PRs are related, so check this before you count a finding: the report's `Covered by` field, the other PRs' files and "not fixed here" notes, and the Jira tickets they name.
4. If any finding is blocking, submit `REQUEST_CHANGES`. Otherwise submit `APPROVE`.

Approve once the PR's new or updated tests pass at the reviewed head. Don't wait for the rest of the suite: it has flaky tests, and an unrelated failure needs no rerun. Find the CI jobs that run those tests from the `testsuite` directories in `phpunit.xml` (for example `app/Listings/Tests` runs in `tests (Listings)`). If they are still running, add `<pr> <sha> <report> <job>|<job>` to `.awaitci`, for example `12711 9a1fc2f... 12711.md tests (Listings)|tests (Legacy Support)`, and wait for CIDONE. If the PR's own tests fail, don't approve: tell the user. Request changes does not wait for CI.

Read the whole Likelihood text, not only its first word. In one case, "Confirmed" described a missing check, while the same finding said no bypass could happen in practice. Judge the likelihood of the harm, and tell the user when you rate it lower than the label.

If a finding has no Likelihood field, do not guess. Re-ask the agent, or start a short follow-up review that asks only for that finding's likelihood.

GitHub refuses approve and request changes on your own PRs. Skip those, and say so in the report to the user.

## What goes where

- **Inline comments:** one per blocking finding, on its diff line. This applies even if the report placed the finding in the body: check the file's patch hunks first. A line counts if it falls inside a hunk's new-side range (`@@ -a,b +c,d @@` covers lines c to c+d-1).
- **Review body:** a brief overview of what the change does and what was verified. Add any blocking finding that cannot be anchored to a diff line.
- **Leave out of the body:** every P3 and P4 finding, every finding with Medium or Low likelihood, and test gaps. The user asked for this: the summary should hold only what blocks the merge, plus the overview.
- **Pin and clean:** set `commit_id` to the head the agent reviewed. Strip `[V]`, `[I]` and `[G]` tags. Don't include local paths or the report file name.

## Inline comment format

Use the toolkit-code-review finding format without Location, since the comment sits on the line:

```markdown
**[P2 - High] Short descriptive title**

- **Problem:** What is wrong, the execution path and the trigger.
- **Likelihood:** High/Confirmed, and the conditions.
- **Impact:** The practical consequence.
- **Recommendation:** The smallest reasonable fix, and the test that would catch it.
```

## Submitting on GitHub

Build the payload with `jq` or Python, so quotes and newlines stay valid JSON, and post it in one call:

```bash
jq -n --arg c "$HEAD_SHA" --arg b "$BODY" --argjson comments "$COMMENTS_JSON" \
  '{commit_id:$c, event:"REQUEST_CHANGES", body:$b, comments:$comments}' \
| gh api -X POST repos/<owner/repo>/pulls/<n>/reviews --input - --jq '"\(.state) \(.html_url)"'
```

`COMMENTS_JSON` is a list of `{"path": "...", "line": <new-side line>, "side": "RIGHT", "body": "..."}`. For an approval, drop `comments` and set `event:"APPROVE"`.

If you learn after posting that another PR or ticket covers a blocking finding, ask the user, then reply on that finding's inline thread (`gh api -X POST repos/<owner/repo>/pulls/<n>/comments/<comment-id>/replies -f body=...`) naming the PR or ticket. For a finding in the body, add a PR comment instead. Keep Request changes while other blocking findings remain.

Before you post, confirm the head still matches the reviewed SHA (`gh pr view <n> --json headRefOid`). If it moved, the next CHANGED event will start a re-review, so don't post a stale verdict.

## Submitting on GitLab

GitLab has no single review call, so post in pieces. `<project>` is the URL-encoded path, for example `vendor-platform%2Fphp-archetype%2Feloquent-compatibility`.

1. Confirm the head still matches the reviewed SHA, and read the diff refs:
   ```bash
   glab api projects/<project>/merge_requests/<n> | jq '{sha, diff_refs}'
   ```
2. For each blocking finding, open a diff discussion on its new-side line. Build the JSON with `jq`:
   ```bash
   jq -n --arg body "$BODY" --arg path "$FILE" --argjson line "$LINE" --argjson r "$DIFF_REFS" \
     '{body:$body, position:{position_type:"text", base_sha:$r.base_sha, start_sha:$r.start_sha,
       head_sha:$r.head_sha, old_path:$path, new_path:$path, new_line:$line}}' \
   | glab api -X POST projects/<project>/merge_requests/<n>/discussions --input -
   ```
3. Post the overview as a note: `glab mr note <n> -m "$OVERVIEW"`.
4. The verdict:
   - **Approve:** `glab mr approve <n>`.
   - **Request changes:** start the overview with "Changes requested", and do not approve. If you approved an earlier head, run `glab mr revoke <n>`. The REST API offers no request-changes state, so tell the user it shows as unresolved threads, not a formal "Changes requested".

Replies to an existing discussion go to `projects/<project>/merge_requests/<n>/discussions/<discussion-id>/notes` with `-f body=...`.

After every GitLab post, make sure `.rereviewed` has `<n> <sha>`: the watcher uses it as the MR's baseline.

