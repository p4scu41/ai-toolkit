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
  - Write
  - MultiEdit
  - NotebookEdit
---

# QA Testing Plan Generator

Produce a reproducible manual QA plan. Keep the workflow read-only. Edits, destructive commands, and posting require an explicit request.

1. **Confirm scope.** Start with `$ARGUMENTS` and conversation context. For a proposed fix without an implementation target, derive cases from the investigation, preserve its evidence links, and label assumptions. Open investigation sources only for facts needed to write the cases. For code changes, reuse verified PR/MR details, diff or changed files, Jira criteria, and implementation notes. Refresh the diff when the base, head, or relevant working-tree state changes. Reuse PR/MR identity and Jira criteria while they remain current. Fetch only missing or stale fields needed to account for changed files, endpoints, migrations, and config. Consult CI or review threads only when requested or when they resolve a specific QA gap.
2. **Find prerequisites.** When reviewing code changes, inspect changed files and direct callers or policies for missing setup details. Identify environments, flags and config, roles and tenants, scopes, seeded data, account states, workers, migrations, cache clears, and external mocks as applicable.
3. **Design cases.** Describe what the change actually does and use the acceptance criteria for expected outcomes. Flag visible mismatches as cases likely to fail. Cover core criteria, authorization and tenant boundaries, validation and failure cases, and regressions for shared paths or API consumers. Consider empty, null, or boundary values, duplicates, invalid payloads, and dependency failures. Expand permission cases for policy, middleware, or query changes. Use actual controls, exact inputs, reproducible steps, and observable outcomes. Scale coverage to risk.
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
