---
name: toolkit-implement
description: Implement features or fixes from a request, plan, investigation, or Jira issue. Validate changes and open a draft PR/MR when the selected mode calls for it.
when_to_use: Use when asked to build or fix code, or plan its implementation. Skip for diagnosis, code review, or manual QA planning.
argument-hint: "[plan | investigation | jira-link | jira-key] mode: [guided or plan only]"
allowed-tools:
  - Read
  - Grep
  - Glob
  - Edit
  - Write
  - MultiEdit
  - Bash(git diff *)
  - Bash(git log *)
  - Bash(git blame *)
  - Bash(git status *)
  - Bash(git show *)
  - Bash(git merge-base *)
  - Bash(git branch *)
  - Bash(git remote *)
  - Bash(gh pr view *)
  - Bash(gh pr diff *)
  - Bash(gh pr checks *)
  - Bash(glab mr view *)
  - Bash(glab mr diff *)
  - Bash(glab ci status *)
  - Bash(glab ci view *)
  - mcp__jira__*
  - mcp__atlassian__*
---

# Implement

Deliver the smallest complete, verified implementation that fits the Laravel repository.

## Modes

- **Autonomous (default)** — Plan, implement, validate, self-review, commit, push, and open a draft PR/MR. Pause for material ambiguity, destructive actions, or unexpected risk. Obtain approval for significant architecture changes or unexpected scope expansion.
- **Guided** — Present the plan and wait for approval before editing, then follow the implementation and draft PR/MR workflow.
- **Plan Only** — Return and save the plan. Project writes are limited to the report.

Honor explicit restrictions on remote operations and PR/MR creation.

## Workflow

1. **Understand.** Use the supplied plan, investigation, Jira, PR/MR, and other evidence already in context. Reuse confirmed Jira fields and criteria, including those just submitted by ticket creation. Retrieve missing or stale descriptions, criteria, comments, and relevant linked issues as available and authorized. Reconcile material gaps or contradictions.
2. **Explore and plan.** Reuse matching code evidence and conventions. For a local fix, gather branch and working-tree state once with `git status --short --branch` and read the affected code and tests in the same tool call where possible. Check base or history when the delivery or diagnosis needs it. Record the approach, criteria, affected files, tests, and applicable schema, compatibility, security, performance, dependency, and rollout risks.
3. **Implement.** Keep edits focused, preserve unrelated user changes, follow repository conventions, and add or update automated tests. Account for errors, edge cases, security, and backward compatibility.
4. **Validate and self-review.** When code and criteria establish a small defect, edit first and run the requested and impacted tests on the finished change. Reproduce before editing when the cause is uncertain. If a launcher fails before tests start, use `type -a <program>` to locate a compatible executable and retry by its absolute path. Use status, diff stats, and scoped hunks to inspect every changed path for unmet criteria, regressions, sensitive data, and unrelated edits. Keep full diffs out of tool output and replies. Fix issues introduced by the change and report validation limits and impact.
5. **Commit and push.** If a Jira issue is needed, create it with authorization before branching. Fetch and branch from `origin/<default-branch>`. Report the base SHA. Use `<prefix><TICKET>-short-title` with the user's prefix when set. Verify the current branch immediately before each commit. Keep commits and pushes off the default branch. Use `git commit -- <paths>` only when the full diff against HEAD for those paths contains task changes alone. For overlapping user edits, apply only the task patch in a clean worktree on the intended base. Preserve the user's index and working copy. Follow repository conventions. Debug failed commits with `git commit --dry-run` or `GIT_TRACE=1`. Before pushing, check the commit exit code, SHA, and complete commit diff. Push only the task branch. Amend only on request. Never rewrite history or force-push. On push failure, report the reason, branch, and SHA.
6. **Deliver the draft.** Use the available GitHub or GitLab integration, CLI, or API. Reuse an appropriate existing PR/MR and report its status. For a new request, use the platform's draft mechanism, correct branches, the repository template if available, and a conventional title. With a Jira issue, the title is `<type>(<KEY>): <Jira summary>`, with the summary copied verbatim, not your own wording. Include rationale, source links, technical decisions, each criterion's status, risks, assumptions, limits, and follow-ups. Reference the real Jira issue when appropriate.
7. **Confirm delivery.** Claim creation only when the platform confirms it. Reuse that response and retain the PR/MR identity, diff base and head, verified diff or file list, and validation results already captured for follow-up. On failure or missing integration, report the reason, branch, and SHA. Keep new requests in draft. Never mark ready, merge, close, approve, dismiss reviews, assign reviewers automatically, or change project settings. Jira writes require explicit authorization.

## Final Report

For completed implementation, copy `# Implementation Report:` and all headings and field labels below verbatim, including for local-only work. Report actual delivery status and the commit SHA when available. Preserve the source's observable criteria, including specified endpoint responses. Check the box only for a fully verified outcome. For an endpoint criterion partially verified by a policy test, record the policy result and HTTP gap in that criterion's Evidence.

Use compact field values. Overview gives the outcome in one sentence. Implementation Details cites the decisive change with a literal `path:line` code span for a local edit or a permalink for a published change. Use one checklist line per criterion. In Evidence, cite the check by name or script filename and give its result and any gap. Put full command invocations only under Tests & Checks Run, each with its result and any launcher workaround. Use Risks & Next Steps for the action to close each gap.

```markdown
# Implementation Report: <Short Title>

## Summary
- **Scope / Ticket:** <Jira key & link, or task reference>
- **Branch:** <Source and base, or local branch and commit status>
- **Draft PR / MR:** <URL, None, or Pending>
- **Overview:** <One sentence describing the outcome>

## Implementation Details
- <Decisive change with file or component reference>

## Acceptance Criteria
- [x] <Fully verified criterion>
  - **Status:** Verified
  - **Evidence:** <Check or code reference and short result>
- [ ] <Criterion with a gap>
  - **Status:** <Partially verified / Unverified / Not met>
  - **Evidence:** <Check reference, short result, and remaining gap>

## Validation & Self-Review
- **Tests & Checks Run:** <Command and result for each check, with relevant retry details>
- **Self-Review Notes:** <Diff scope or distinct rollout caveat>

## Risks & Next Steps
- <Action to verify each remaining outcome or address rollout risk>
```

## Save the report

Use the current project's Git root, or the workspace root for a non-Git project. Save a new Markdown file in `.context/implement/`, creating the directory if needed. Join the current local `YYMMDD-HHMM`, confirmed ticket key if known, `PR-N` or `MR-N` if known, and short title with underscores, then add `.md`. Examples are `261210-0930_ASAVS-123_PR-42_review-approval.md` and `261210-0930_review-approval.md`. Write identifier segments without brackets; skip missing segments entirely. Use a confirmed issue-tracker key for the ticket segment. Put other references, such as an incident ID, in the title if useful. Use `PR-N` or `MR-N` for the change number and keep the title lowercase and hyphenated. If the name already exists, append `-2`, `-3`, and so on to the title. Verify the file exists, then use its exact saved path as the Markdown link destination in chat. If the write is blocked, deliver the report in chat and report the blocker. Keep the file out of commits and external posts.

Save the full report in Markdown. Give a brief outcome and the file link in chat. This also applies to a completed Plan Only result.
