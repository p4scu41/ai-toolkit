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
- **Plan Only** — Return the plan. Leave files, commits, branches, and PRs/MRs untouched.

Honor explicit restrictions on remote operations and PR/MR creation.

## Workflow

1. **Understand.** Use the supplied plan, investigation, Jira, PR/MR, and other evidence already in context. Reuse confirmed Jira fields and criteria, including those just submitted by ticket creation. Retrieve missing or stale descriptions, criteria, comments, and relevant linked issues as available and authorized. Reconcile material gaps or contradictions.
2. **Explore and plan.** Reuse cited code locations and conventions where the files still match. Check the current working tree, branch, and intended base before editing. Inspect affected architecture and tests, then record the approach, requirements, criteria, affected files, schema or migration needs, API compatibility, security, performance, tests, dependencies, and risks.
3. **Implement.** Keep edits focused, preserve unrelated user changes, follow repository conventions, and add or update automated tests. Account for errors, edge cases, security, and backward compatibility.
4. **Validate and self-review.** Run only new, updated, or impacted tests. Review the complete diff against acceptance criteria, including unintended changes, regressions, missing cases, sensitive data, and unrelated work. Investigate failures, fix issues introduced by the change, and report validation limits and impact.
5. **Commit and push.** Use a feature or fix branch off the correct base. Commit only task changes using repository conventions. Capture the SHA and push to the configured remote without altering unrelated branches. Amend only on explicit request. Never rewrite history or force-push. On push failure, report the reason, local branch, and SHA.
6. **Deliver the draft.** Use the available GitHub or GitLab integration, CLI, or API. Reuse an appropriate existing PR/MR and report its status. For a new request, use the platform's draft mechanism, correct branches, a conventional title with the Jira key when applicable, and the repository template if available. Include rationale, source links, technical decisions, each criterion's status, risks, assumptions, limits, and follow-ups. Reference the real Jira issue when appropriate.
7. **Confirm delivery.** Claim creation only when the platform confirms it. Reuse that response and retain the PR/MR identity, diff base and head, verified diff or file list, and validation results already captured for follow-up. On failure or missing integration, report the reason, branch, and SHA. Keep new requests in draft. Never mark ready, merge, close, approve, dismiss reviews, assign reviewers automatically, or change project settings. Jira writes require explicit authorization.

## Final Report

For completed implementation, use all headings and field labels below, including for local-only work. Report actual validation and delivery status and the commit SHA when available.

```markdown
# Implementation Report: <Short Title>

## Summary
- **Scope / Ticket:** <Jira key & link, or task reference>
- **Branch:** From `<branch-name>` to `<base-branch>`
- **Draft PR / MR:** <URL, or "Not created / Pending">
- **Overview:** <1–2 sentences describing what was implemented and why>

## Implementation Details
- Important technical decisions.

## Acceptance Criteria
- [x] <Criterion 1 — how it was satisfied>
- [x] <Criterion 2 — how it was satisfied>

## Validation & Self-Review
- **Tests & Checks Run:** <Commands executed and pass/fail summary>
- **Self-Review Notes:** <Key edge cases verified, migrations/flags touched, or caveats>

## Risks & Next Steps
- <Any remaining manual QA focus areas, rollout notes, or follow-up tasks>
```
