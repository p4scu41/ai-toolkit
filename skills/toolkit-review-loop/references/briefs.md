# Agent briefs

Each review agent knows only its brief. The briefs work for any agent that has the `toolkit-code-review` skill; if the chosen agent lacks it, give the skill's path or ask the user. Bullets marked (Aryeo only) apply to the Aryeo repository: drop them elsewhere and add the project's own conventions. Fill in the `<...>` fields from the selected review target. Use its host and repository in forge commands. For another repository, retrieve revision-specific files from its forge or use a scratch checkout of that repository. Fetch or inspect local `origin` refs only when they refer to the selected target. For GitLab projects other than eloquent-compatibility, substitute the selected URL and project conventions. A review agent can ignore a read-only brief, so check GitHub or GitLab for posts before you close the agent.

## Contents

- First review of a GitHub PR
- Re-review of a GitHub PR
- First review of a GitLab MR (eloquent-compatibility)
- Focus bullets by kind of change

## Verified evidence handoff

Replace `<verified-evidence>` in each brief with verified facts: forge, repository, PR/MR number, target ref and tip SHA, effective diff base SHA, reviewed head SHA, and when each source was checked. For GitLab, preserve the complete `diff_refs` from the MR. Keep this revision evidence with the worker's brief for posting. Include the pinned diff or its path/link, CI status and jobs for that head, and coverage of review threads, review bodies, and general comments. Distinguish verified empty sources from missing sources. Include stable artifact links or paths plus the relevant facts when a full result is large. Omit unknown fields. Reuse matching evidence and fetch only gaps or stale data. If the head, target ref, or effective diff base changed, refresh the affected evidence before reviewing.

## First review of a GitHub PR

```text
Use the `toolkit-code-review` skill to review GitHub PR #<n> in <owner/repo> ("<title>"). Read-only review.

Verified evidence: <verified-evidence>. Reuse matching evidence and fetch only missing or stale evidence.

Rules:
- Do NOT post anything to GitHub: no comments, no reviews, no approvals, no labels. Do not change Jira.
- Keep the shared checkout read-only except for <report-path>. For missing evidence, use `gh pr view <n> -R <host/owner/repo>`, `gh pr diff <n> -R <host/owner/repo>`, or `git show` at the reviewed SHA. Use the forge-provided PR diff or compare the recorded head with the merge base of the PR's actual target ref and head.
- Fill gaps in the feedback from these three sources: reviewThreads, `gh api repos/<owner/repo>/pulls/<n>/reviews` bodies, and issue comments. Do not repeat points already raised unless they are still unfixed.
- Verify CI for the reviewed head. If missing or stale, use `gh pr checks <n> -R <host/owner/repo>`.
- Check each invariant the PR description or a design record claims against every code path that could break it.
- PRs with the watched labels (<labels>) are related: an issue in this PR may already be fixed, or planned, in another one. Before you raise a finding, check the other open and recently merged PRs with that label (`gh pr list -R <host/owner/repo> --label <label> --state all` for each label), their descriptions' "not fixed here" notes, and their Jira tickets. If another PR or ticket covers it, say so in the finding (`**Covered by:** #<pr> or <TICKET>`) and judge whether this PR still needs it before that one merges.
- For a confirmed stack, identify the parent by matching its source branch to this change's target branch or verifying an explicit dependency. Read the parent's open threads and latest commits. Attribute parent-only findings to the parent and raise regressions introduced by this change here.
- <focus bullets for this change>
- (Aryeo only) The compat package is https://gitlab.zgtools.net/vendor-platform/php-archetype/eloquent-compatibility (check the version pinned in composer.lock); read it with `glab -R vendor-platform/php-archetype/eloquent-compatibility` if a claim depends on it.
- Check the project's own conventions (in Aryeo, the "Project conventions" section of AGENTS.md): model queries and relationships over DB::table/raw SQL, events not bypassed, tenant-scoped policies, Form Requests read bound models with `$this->route('name')`, factories with ::new() and recycle(), class-based PHPUnit tests. Query through relationships, e.g. `$group->listing()->withTrashed()->value(...)` over `Listing::whereKey($fk)`.

Output: write the report once to <report-path> in the skill's Final Report format. Every finding MUST have the full severity label in its heading (for example `[P2 - High]`) and a `**Likelihood:**` field that starts with High, Medium, Low or Confirmed. Each finding's Location must say inline (on a diff line, with the exact new-side line number) or body.
```

## Re-review of a GitHub PR

Use the new <report-path> reserved by the loop for this round. Supply the relevant <earlier-report-paths> for the same PR.

```text
Use the `toolkit-code-review` skill to RE-REVIEW GitHub PR #<n> in <owner/repo> ("<title>"). Read-only. The goal is to validate that the earlier findings were fixed.

Verified evidence: <verified-evidence>. Reuse matching evidence and fetch only missing or stale evidence.

Rules:
- Do NOT post anything to GitHub: no comments, no reviews, no approvals, no labels, no thread resolution. Do not change Jira.
- Keep the shared checkout read-only except for <report-path>. For missing evidence, use `gh pr view -R <host/owner/repo>`, `gh pr diff -R <host/owner/repo>`, or `git show` at the reviewed SHA.
- The last posted review by `<authenticated-login>` is at commit <base-sha>. Earlier reports: <earlier-report-paths>. The PR's own new commits since then: <short-sha "subject" for each>. Exclude commits already reachable from the PR's actual target ref. Use the current PR diff to attribute findings.
- Account for every earlier finding, filling gaps from these three GitHub sources: reviewThreads (including resolved and outdated), `gh api repos/<owner/repo>/pulls/<n>/reviews` bodies (from every reviewer), and issue comments. Read the author's replies.
- For each earlier finding, verify the current code and give a status: Fixed, Partly fixed, Not fixed, Deferred (name the ticket or PR), or Disputed (judge whether the reply holds). Cite file:line evidence and check that each fix has a test that would fail without it. A test-only commit cannot fix a production-code finding.
- PRs with the watched labels (<labels>) are related: an issue in this PR may already be fixed, or planned, in another one. Before you raise a finding, check the other open and recently merged PRs with that label (`gh pr list -R <host/owner/repo> --label <label> --state all` for each label), their descriptions' "not fixed here" notes, and their Jira tickets. If another PR or ticket covers it, say so in the finding (`**Covered by:** #<pr> or <TICKET>`) and judge whether this PR still needs it before that one merges.
- For a confirmed stack, identify the parent by matching its source branch to this change's target branch or verifying an explicit dependency. Read the parent's open threads and latest commits. Attribute parent-only findings to the parent and raise regressions introduced by this change here.
- Then review the new commits for new defects: <focus bullets for the new commits>. Check the "Project conventions" section of AGENTS.md.
- Verify CI for the reviewed head. If missing or stale, use `gh pr checks <n> -R <host/owner/repo>`.

Output: write the report once to <report-path>. Start with the verdict and CI status, then a table of earlier findings (severity label, status, evidence), then new findings ranked by severity, then missing tests. Every finding, earlier or new, that is not Fixed MUST carry its full severity label (for example `[P2 - High]`) and a `**Likelihood:**` field that starts with High, Medium, Low or Confirmed. Each new finding's Location must say inline (exact new-side line number) or body.
```

## First review of a GitLab MR (eloquent-compatibility)

Start the agent with `working_dir` set to the local package clone. That clone's `origin` points at GitHub. Use GitLab for missing MR evidence.

```text
Use the `toolkit-code-review` skill to review GitLab MR !<n> in https://gitlab.zgtools.net/vendor-platform/php-archetype/eloquent-compatibility ("<title>"). Read-only review.

Verified evidence: <verified-evidence>. Reuse matching evidence and fetch only missing or stale evidence.

Rules:
- Use `glab` with `-R vendor-platform/php-archetype/eloquent-compatibility` (host gitlab.zgtools.net). The local clone's `origin` points at GitHub, not GitLab: do not use it for the MR.
- Do NOT post anything to GitLab: no notes, no threads, no approvals, no label or status changes.
- Keep the shared local clone read-only except for <report-path>. If a code question needs a checkout, clone the selected GitLab repo into a scratch directory and inspect the reviewed SHA. Report what you ran.
- Read the package's AGENTS.md, and the parts of docs/specification and docs/decisions that the MR touches or relies on.
- Fill missing feedback with `glab mr view <n> -R ... --comments` and the discussions API (`glab api projects/vendor-platform%2Fphp-archetype%2Feloquent-compatibility/merge_requests/<n>/discussions`), including resolved threads.
- Use the forge-provided MR diff or compare its recorded head against the merge base of its actual target ref and head.
- For a confirmed stack, identify the parent by matching its source branch to this change's target branch or verifying an explicit dependency. Read the parent's open threads and latest commits. Attribute parent-only findings to the parent and raise regressions introduced by this change here.
- Verify the MR pipeline for the reviewed head, reading it only if missing or stale.
- <focus bullets: SQL correctness, the index each read needs, every statement's locks, the Aryeo maps that use the changed API (read-only, in the Aryeo checkout), and any overlap with other open MRs>
- Check each invariant the MR description or a design record claims against every code path that could break it. Check the tests would fail without the change.

Output: write the report once to <report-path> from the brief, in the shared project's `.context/code-review/`. Include the severity label and a Likelihood field on every finding.
```

## Focus bullets by kind of change

Pick the bullets that match the diff. They point the agent at the failure modes this codebase has hit before.

- **Narrowed columns (`select`, `only`, partial models):** trace every reader of the model, including resources, Inertia props, Vue, accessors, observers and the compat write overlay. Flag any column no longer loaded (`MissingAttributeException` under strict mode, or a silent null). Keep ids and foreign keys for eager loads.
- **Deletes or writes on partial models:** check every `deleting`/`deleted` hook for columns it needs (file paths, Uploadcare ids, `listing_id`, thumbnail reset). Check each delete still goes through Eloquent per model so events run.
- **Batched or grouped queries:** counts must match the old per-row ones, including zero rows (a missing group key reads as 0), soft deletes and duplicates. The batch must be bounded to the requested ids. Reuse the existing helper if one exists.
- **Tenant boundaries:** posted ids from another listing or company must be refused or ignored as before. Authorization stays scoped to the route-bound model.
- **Served views and compat maps:** the query must work before and after each map installs, without serving every row's computed position.
- **Migrations, indexes and backfills:** read `.agents/skills/postgres-migrations/SKILL.md` and the table metrics. Build indexes `CONCURRENTLY` outside a transaction, match the query's exact predicate, keep `pgsql-schema.sql` in sync, and make backfills batched, idempotent and dry-run capable. If the migration releases before the compat map installs, no `_retained` view check is needed.
- **Queued jobs:** jobs serialized by old code must run on new code, and the other way round. Dispatch after the transaction commits. Check `retryUntil`, `retry_after`, the queue timeout and lock expiry.
- **UI:** read `.agents/skills/runway/SKILL.md`, check responsive layout and accessibility basics.
- **Stacked or two-part PRs:** find the other part, check whether it has merged and released, and check deploy order across mixed worker versions.
