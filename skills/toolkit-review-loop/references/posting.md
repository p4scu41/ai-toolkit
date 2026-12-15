# Posting a review

You, not the review agent, post the review. The agent's verdict is advice only: the rule below decides.

## The rule

1. List every finding in the report that is still open: new findings, plus earlier findings marked Not fixed or Partly fixed.
2. A finding is **blocking** if it is `[P1 - Critical]` at any likelihood, or a P2 or P3 with Likelihood High or Confirmed.
3. A finding that another related PR or a tracked ticket already fixes or plans is not blocking here, unless this PR makes it worse or must not merge without that fix. The labeled PRs are related, so check this before you count a finding: the report's `Covered by` field, the other PRs' files and "not fixed here" notes, and the Jira tickets they name.
4. If any finding is blocking, submit `REQUEST_CHANGES`. Otherwise submit `APPROVE`.

Approve once the PR's new or updated tests pass at the reviewed head. Don't wait for the rest of the suite: it has flaky tests, and an unrelated failure needs no rerun. Find the CI jobs that run those tests from the `testsuite` directories in `phpunit.xml` (for example `app/Listings/Tests` runs in `tests (Listings)`). If they are still running, add `<pr> <sha> <report> <job>|<job>` to `.awaitci` using the project-relative report path from `.pending`, and wait for CIDONE. If the PR's own tests fail, don't approve: tell the user. Request changes does not wait for CI.

Read the whole Likelihood text, not only its first word. In one case, "Confirmed" described a missing check, while the same finding said no bypass could happen in practice. Judge the likelihood of the harm, and tell the user when you rate it lower than the label.

If a finding has no Likelihood field, do not guess. Re-ask the agent, or start a short follow-up review that asks only for that finding's likelihood.

The user's own PRs are skipped before review, so they never reach this step. GitHub refuses approve and request changes on them anyway.

## What goes where

- **Inline comments:** one per blocking finding, on its diff line. This applies even if the report placed the finding in the body: check the file's patch hunks first. A line counts if it falls inside a hunk's new-side range (`@@ -a,b +c,d @@` covers lines c to c+d-1).
- **Review body:** a brief overview of what the change does and what was verified. Add any blocking finding that cannot be anchored to a diff line.
- **Keep in the saved report:** nonblocking findings and test gaps.
- **Cite standards:** when a finding says the change breaks a standard, quote the standard's sentence verbatim and link to the standard's page, for example a requirement ID such as RTL-12 with its source file in the standards repository. A rule ID alone is not enough: the author must be able to read the rule without asking.
- **Pin and clean:** set `commit_id` to the head the agent reviewed. Strip `[V]`, `[I]` and `[G]` tags. Don't include local paths or the report file name.

## Inline comment format

Copy the four Markdown field labels below verbatim, including the colon inside the bold text. Replace the field values with the finding's evidence. On the `- **Likelihood:**` line, put the assessed level first, followed by the conditions. Keep the finding's severity in the title. The diff anchor supplies the location.

```markdown
**[P3 - Medium] Short descriptive title**

- **Problem:** What is wrong, the execution path and the trigger.
- **Likelihood:** High. Conditions that make the impact likely.
- **Impact:** The practical consequence.
- **Recommendation:** The smallest reasonable fix, and the test that would catch it.
```

## Submitting on GitHub

Before submitting, check each inline comment's Markdown body against the template above. Build the payload with `jq` or Python, so quotes and newlines stay valid JSON, and post it in one call:

```bash
jq -n --arg c "$HEAD_SHA" --arg b "$BODY" --argjson comments "$COMMENTS_JSON" \
  '{commit_id:$c, event:"REQUEST_CHANGES", body:$b, comments:$comments}' \
| gh api --hostname <host> -X POST repos/<owner/repo>/pulls/<n>/reviews --input - --jq '"\(.state) \(.html_url)"'
```

`COMMENTS_JSON` is a list of `{"path": "...", "line": <new-side line>, "side": "RIGHT", "body": "..."}`. For an approval, drop `comments` and set `event:"APPROVE"`.

If you learn after posting that another PR or ticket covers a blocking finding, ask the user, then reply on that finding's inline thread (`gh api --hostname <host> -X POST repos/<owner/repo>/pulls/<n>/comments/<comment-id>/replies -f body=...`) naming the PR or ticket. For a finding in the body, add a PR comment instead. Keep Request changes while other blocking findings remain.

Before you post, confirm the head still matches the reviewed SHA (`gh pr view <n> -R <host/owner/repo> --json headRefOid,state,isDraft,author`). If it moved, the next CHANGED event will start a re-review, so don't post a stale verdict.

## Submitting on GitLab

GitLab has no single review call, so post in pieces. `<project>` is the URL-encoded path, for example `vendor-platform%2Fphp-archetype%2Feloquent-compatibility`.

1. Confirm the head still matches the reviewed SHA, and read the diff refs:
   ```bash
   glab api --hostname <host> projects/<project>/merge_requests/<n> | jq '{sha, diff_refs}'
   ```
2. For each blocking finding, open a diff discussion on its new-side line. Build the JSON with `jq`:
   ```bash
   jq -n --arg body "$BODY" --arg path "$FILE" --argjson line "$LINE" --argjson r "$DIFF_REFS" \
     '{body:$body, position:{position_type:"text", base_sha:$r.base_sha, start_sha:$r.start_sha,
       head_sha:$r.head_sha, old_path:$path, new_path:$path, new_line:$line}}' \
   | glab api --hostname <host> -X POST projects/<project>/merge_requests/<n>/discussions --input -
   ```
3. Post the overview as a note: `glab mr note <n> -R <project-url> -m "$OVERVIEW"`.
4. The verdict:
   - **Approve:** `glab mr approve <n> -R <project-url>`.
   - **Request changes:** start the overview with "Changes requested", and do not approve. If you approved an earlier head, run `glab mr revoke <n> -R <project-url>`. The REST API offers no request-changes state, so tell the user it shows as unresolved threads, not a formal "Changes requested".

Replies to an existing discussion go to `projects/<project>/merge_requests/<n>/discussions/<discussion-id>/notes` with `-f body=...`.

After every GitLab post, make sure `.rereviewed` has `<n> <sha>`: the watcher uses it as the MR's baseline.

