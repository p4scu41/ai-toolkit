---
name: toolkit-testing-plan
description: >
  Generate a detailed, risk-based QA testing plan and structured test cases from current
  implementation context (such as `toolkit-implement` output), git diffs, branches, GitHub
  Pull Requests, or GitLab Merge Requests. Identifies required environment configuration,
  test data setup, happy-path flows, edge cases, and regression checks. Use when asked to
  create a test plan, QA checklist, or verification steps for code changes. Do NOT invoke
  when asked to perform a code review, write automated unit tests, or fix bugs.
when_to_use: >
  Invoke when the user asks for a testing plan, QA plan, manual verification steps, or test
  cases after implementing changes or for a PR, MR, or branch. Skip when asked to review
  code or write automated test files.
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
  - Write
  - MultiEdit
  - NotebookEdit
---

# QA Testing Plan Generator

Act as a Senior Principal Software & QA Engineer. Produce a reproducible manual QA plan based on actual changes, permissions, and acceptance criteria. Keep the workflow read-only. File edits, destructive commands, and posting to GitHub, GitLab, or Jira require an explicit request.

1. **Confirm scope.** Start with `$ARGUMENTS` and conversation context, including toolkit-implement output, recent edits, Jira criteria, and implementation notes. Account for all changed files, endpoints, migrations, and configuration. Reuse verified PR/MR and Jira details. Fetch only missing context using `git remote -v`, `gh pr view`, `glab mr view`, or read-only Jira tools as appropriate.
2. **Find prerequisites.** Limit source inspection to changed files and their direct callers and policies. Identify required environments, config and flag states, personas, roles, tenant types, auth scopes, seeded records and account states, workers, migrations, cache clears, and external mocks.
3. **Design cases.** Cover core flows against acceptance criteria, unauthorized or wrong-role and cross-tenant access, validation and failure cases, and regressions or compatibility for shared paths and API consumers. Consider boundaries, empty or null values, duplicates, invalid payloads, and external failures. Expand permission coverage for policy, middleware, or query changes. Scale coverage to risk and omit categories that do not apply. Use existing features and controls, exact inputs or payloads, concrete steps, and observable outcomes a tester can verify.
4. **Deliver the plan.** Use the template below and omit inapplicable sections.

```markdown
# Testing Plan: <PR/MR Title or Short Feature Summary>

## Overview
- **Scope:** <Branch, PR/MR link/number, and Jira ticket if found>
- **Summary of Changes:** <1–2 sentences describing what changed and what needs verification>

## Environment & Setup Requirements
- **Feature Flags / Config:** <Required flags or env vars, or "None">
- **User Personas & Roles:** <Accounts/roles needed to run the cases>
- **Test Data & Preconditions:** <Required records, states, migrations, or background workers>

## Test Cases

### 1. Happy Path

- **Case #1: <Short Descriptive Title>**
  - **Persona:** <Role / user type performing the action>
  - **Preconditions:** <Specific starting state or data needed for this case>
  - **Action:** <Step-by-step action, endpoint request, or UI interaction>
  - **Outcome:** <Concrete, observable expected result (UI state, HTTP status/payload, DB state, or side effect)>

### 2. Edge Cases & Error Handling

- **Case #2: <Short Descriptive Title>**
  - **Persona:** <Role / user type>
  - **Preconditions:** <Specific starting state or data needed for this case>
  - **Action:** <Boundary condition, invalid input, or failure trigger>
  - **Outcome:** <Expected graceful failure, validation error, or fallback behavior>

### 3. Permissions & Regression Checks
- [ ] **<Regression / Auth Check #1>:** <What existing behavior or unauthorized path to verify and expected result>
- [ ] **<Regression / Auth Check #2>:** <What existing behavior or unauthorized path to verify and expected result>
```
