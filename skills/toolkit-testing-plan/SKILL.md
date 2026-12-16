---
name: toolkit-testing-plan
description: Create risk-based manual QA plans, checklists, and test cases from investigation findings or scoped code changes. Cover setup, permissions, and regressions.
when_to_use: Use for manual verification. Skip for code review, automated tests, or implementation.
argument-hint: "[branch-name | PR/MR-number | PR/MR-link | Jira-key]"
allowed-tools:
  - Read
  - Grep
  - Glob
  - Bash(git diff *)
  - Bash(git log *)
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
  - mcp__jira__*
  - mcp__atlassian__*
disallowed-tools:
  - Edit
  - MultiEdit
  - NotebookEdit
---

# QA Testing Plan Generator

Produce a reproducible manual QA plan. Keep source and services read-only. Edits beyond the local report, destructive commands, and posting require an explicit request.

1. **Confirm scope.** Resolve `$ARGUMENTS` from the request and context. A complete investigation is sufficient for a proposed fix. Carry forward its evidence links and label assumptions without reopening its sources. For a PR/MR URL, start with the host patch and linked criteria, using matching evidence already in context. Fetch missing metadata, patch, and criteria once. Refresh the diff when the base, head, or relevant working tree changes. Keep current identity and criteria. Use local Git for local targets or a QA question that requires a matching checkout. Read extra sources only on request or for a missing fact that changes the plan.
2. **Find prerequisites.** Identify relevant environments, flags, roles, tenants, scopes, data, account states, workers, migrations, cache clears, and external mocks. Read changed files and direct callers or policies together when needed to resolve missing setup facts.
3. **Design cases.** Describe actual behavior and use acceptance criteria for expected outcomes. Quote the decisive predicate or config value once and mark likely failures in their cases. Cover boundaries, permissions, validation and dependency failures, and regressions. For a gate change on an existing write endpoint, cover enabled, explicitly disabled, and default-disabled paths when applicable. In **Permissions & Regression Checks**, give each applicable gate-enabled check its own line: a foreign-tenant viewer (or the least-privileged equivalent) is denied with unchanged state, a valid missing-resource ID returns the existing response with no writes, and a successful request repeated on the same resource produces no duplicate side effects. A foreign-tenant manager case covers a different role and permission boundary.
4. **Deliver the plan.** Use the template below for the saved Markdown. Copy `# Testing Plan:`, the three `##` headings, and the field labels. Put links and an unambiguous revision in Scope. Give shared data, accounts, and gate defaults once. Include the request method and path when known and the read-back steps in Shared Procedure. Give each case the four labeled fields and keep their values short. Give checklist-wide instructions once above the checklist and one concise line per regression. When a repeat must be idempotent, state “no duplicate side effects” on that checklist line and identify what QA should inspect.

```markdown
# Testing Plan: <PR/MR Title or Short Feature Summary>

## Overview
- **Scope:** <Branch, PR/MR link/number, and Jira ticket if found>
- **Summary of Changes:** <1–2 sentences describing what changed and what needs verification>

## Environment & Setup Requirements
- **Feature Flags / Config:** <Required flags or env vars, or "None">
- **User Personas & Roles:** <Accounts/roles needed to run the cases>
- **Test Data & Preconditions:** <Required records, states, migrations, or background workers>
- **Shared Procedure:** <Common execution and verification steps, when applicable>

## Test Cases

### 1. Happy Path

- **Case #1: <Short title>**
  - **Persona:** <Account>
  - **Preconditions:** <Starting state>
  - **Action:** Shared Procedure, <case input>
  - **Outcome:** <Response and state or side effect>

### 2. Edge Cases & Error Handling

- **Case #2: <Short title>**
  - **Persona:** <Account>
  - **Preconditions:** <Starting state>
  - **Action:** Shared Procedure, <boundary input>
  - **Outcome:** <Rejection or fallback and state>

### 3. Permissions & Regression Checks
- [ ] **<Regression / Auth Check #1>:** <What existing behavior or unauthorized path to verify and expected result>
- [ ] **<Regression / Auth Check #2>:** <What existing behavior or unauthorized path to verify and expected result>
```

## Save the report

At the project's Git root (workspace root without Git), create `.context/testing-plan/` as needed. Save a new Markdown report using local `YYMMDD-HHMM`, an issue-tracker ticket key and `PR-N` or `MR-N` when verified, and a lowercase hyphenated title. Omit unknown identifiers and their underscores. Examples: `261210-0930_ASAVS-123_PR-42_review-approval.md` and `261210-0930_review-approval.md`. Put incident IDs and other references in the title if useful. Append `-2`, `-3`, and so on to the title on collision. Verify the file exists and link to its exact path in chat. If saving is blocked, give the report in chat with the reason. Keep report files and local links out of commits and external posts.

Save the full report in Markdown. Give a brief outcome and the file link in chat. The report is the only project file write in the read-only workflow.
