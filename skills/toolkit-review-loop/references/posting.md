# Posting a review

You, not the review agent, post the review. The agent's verdict is advice only: the rule below decides.

## Verify the revision before posting

On `REPORT` or `CIDONE`, refresh eligibility and match the target ref, effective diff base, and head before triage or CI. Require an open change by another author and readiness unless `--include-draft` was set. Report explicitly requested skips. Recheck before writing after a CI wait or other delay.

- **GitHub:** Read `gh pr view <n> -R <host/owner/repo> --json baseRefName,baseRefOid,headRefOid,state,isDraft,author`. Reuse the reviewed effective base when ref, tip, and head match. If only the tip moved and the current effective base is unavailable, use `git merge-base <baseRefOid> <headRefOid>` with complete local history, or `gh api --hostname <host> 'repos/<owner/repo>/compare/<baseRefOid>...<headRefOid>?per_page=1' --jq .merge_base_commit.sha`. A matching effective base permits posting despite the tip update.
- **GitLab:** Read `glab api --hostname <host> projects/<project>/merge_requests/<n>`. Check `state`, `draft` (or `work_in_progress`), `author`, `target_branch`, and `sha`. Match the `diff_refs` base, start, and head, and reuse them for inline positions.

If eligibility or revision fails verification, hold all writes and keep the report. Record the reason and both known revisions. Let `CHANGED` handle a new head. For a changed target or diff base at the same head, start a fresh review if eligible and no worker covers that revision. Clear stale CI waits.

## The rule

1. Use the completed report's new, Not fixed, and Partly fixed findings. Reuse the report's evidence and links for findings, related changes, and CI. Read a thread, change, or ticket only when a missing fact could change the verdict.
2. A finding is **blocking** if it is `[P1 - Critical]` at any likelihood, or a P2 or P3 with Likelihood High or Confirmed.
3. Exclude findings already fixed or planned in a related PR or tracked ticket unless this change worsens them or requires that fix to merge. Check `Covered by`, related labeled changes and their files or "not fixed here" notes, and named Jira tickets as needed.
4. If any finding is blocking, submit `REQUEST_CHANGES`. Otherwise submit `APPROVE`.

Approve only after every job running new or updated tests passes at the reviewed head. Use current verified job results. Ignore unrelated failures and hold approval for any failure caused by the diff, including tooling, or a failed relevant job. Tell the user why. Map tests to jobs via `phpunit.xml` testsuite directories when needed (`app/Listings/Tests` → `tests (Listings)`). For missing or running jobs, add `<pr> <sha> <report> <job>|<job>` to `.awaitci` using the project-relative path from `.pending` and wait for `CIDONE`. Request changes can proceed before CI finishes.

Read the full Likelihood field and assess the harm described. Explain any downgrade to the user. If missing, ask the worker or run a focused follow-up for that field.

## What goes where

- **Inline comments:** one per blocking finding. Check its new-side anchor in the verified patch, even for findings classified as body. Read only a missing file patch when needed. A hunk `@@ -a,b +c,d @@` covers new lines c through c+d-1.
- **Review body:** a brief overview of what the change does and what was verified. Add any blocking finding that cannot be anchored to a diff line.
- **Keep in the saved report:** nonblocking findings and test gaps.
- **Cite standards:** quote the applicable sentence verbatim and link to its source page.
- **Pin and clean:** set `commit_id` to the head the agent reviewed. Strip `[V]`, `[I]` and `[G]` tags. Don't include local paths or the report file name.

End the GitHub review body or GitLab overview note with this exact footer:

```markdown
_AI-automated review. Findings are suggestions and require human validation before being treated as blockers._
```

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

## Submitting on GitLab

GitLab has no single review call, so post in pieces. `<project>` is the URL-encoded path, for example `vendor-platform%2Fphp-archetype%2Feloquent-compatibility`.

1. For each blocking finding, open a diff discussion on its new-side line using the verified diff refs. Build the JSON with `jq`:
   ```bash
   jq -n --arg body "$BODY" --arg path "$FILE" --argjson line "$LINE" --argjson r "$DIFF_REFS" \
     '{body:$body, position:{position_type:"text", base_sha:$r.base_sha, start_sha:$r.start_sha,
       head_sha:$r.head_sha, old_path:$path, new_path:$path, new_line:$line}}' \
   | glab api --hostname <host> -X POST projects/<project>/merge_requests/<n>/discussions --input -
   ```
2. Post the overview as a note: `glab mr note <n> -R <project-url> -m "$OVERVIEW"`.
3. The verdict:
   - **Approve:** `glab mr approve <n> -R <project-url> --sha "$HEAD_SHA"`.
   - **Request changes:** start the overview with "Changes requested", and do not approve. If you approved an earlier head, run `glab mr revoke <n> -R <project-url>`. The REST API offers no request-changes state, so tell the user it shows as unresolved threads, not a formal "Changes requested".

Replies to an existing discussion go to `projects/<project>/merge_requests/<n>/discussions/<discussion-id>/notes` with `-f body=...`.

After every GitLab post, make sure `.rereviewed` has `<n> <sha>`: the watcher uses it as the MR's baseline.

