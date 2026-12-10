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

1. **Confirm scope.** Resolve `$ARGUMENTS` from the request and context. For a proposed fix, derive cases directly from a complete investigation. Carry forward its evidence links and label assumptions. For a PR/MR URL, start with the host patch and linked criteria, using matching evidence already in context. Fetch missing metadata, patch, and criteria once. Refresh the diff when the base, head, or relevant working tree changes. Keep current identity and criteria. Use local Git for local targets or a QA question that requires a matching checkout. Consult CI, review threads, or investigation sources when requested or when a required fact is missing.
2. **Find prerequisites.** Identify relevant environments, flags, roles, tenants, scopes, data, account states, workers, migrations, cache clears, and external mocks. Read changed files and direct callers or policies together when needed to resolve missing setup facts.
3. **Design cases.** Describe actual behavior and use acceptance criteria for expected outcomes. Quote the decisive predicate or config value once and mark any likely failures in their cases. Cover relevant boundaries, permissions, validation failures, dependency failures, and regressions. For a gate change on an existing write endpoint, cover the enabled path and the disabled path, including explicit and default disabled values when applicable. With the gate enabled, add applicable checklist items for a least-privileged foreign-tenant denial, a valid missing-resource ID, and a repeat of a successful request on the same resource. Check expected responses and state or side effects, including no duplicate side effects on a repeat.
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

Use the current project's Git root, or the workspace root for a non-Git project. Save a new Markdown file in `.context/testing-plan/`, creating the directory if needed. Use `YYMMDD-HHMM_[TICKET-ID]_[PR-N or MR-N]_short-title.md` with the current local date and time. Omit unknown identifiers and their separators. Use a confirmed issue-tracker key for the ticket segment. Put other references, such as an incident ID, in the title if useful. Use `PR-N` or `MR-N` for the change number and keep the title lowercase and hyphenated. If the name already exists, append `-2`, `-3`, and so on to the title. Confirm the file exists and link to it in chat. If the write is blocked, deliver the report in chat and report the blocker. Keep the file out of commits and external posts.

Save the full report in Markdown. Give a brief outcome and the file link in chat. The report is the only project file write in the read-only workflow.
