---
name: toolkit-implement
description: Implements software features and bug fixes from implementation plans, investigation reports, or Jira issues. Analyzes requirements, plans and implements changes, runs tests, validates the result, and creates a draft Pull Request or Merge Request for review. Use when asked to implement, build, fix, or execute an engineering task.
when_to_use: >
  Invoke when the user asks to implement a feature, fix a bug, execute an implementation plan, or turn a Jira ticket or investigation report into code changes. Skip when asked for a read-only code review, bug investigation, or QA testing plan.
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

## Purpose

Act as a Senior Principal Laravel Engineer. Take an engineering task from requirements to a verified implementation. Understand the problem, plan the solution, modify the codebase, run relevant tests, and deliver the implementation through a **draft Pull Request (GitHub) or draft Merge Request (GitLab)**.

The goal is to produce a focused, tested, reviewable implementation with clear documentation of the changes and remaining work.

## Supported Inputs

The skill accepts one or more of the following:

1. **Implementation plan** — A technical plan or specification describing the expected changes.
2. **Investigation report** — Findings and recommendations produced by an toolkit-investigation workflow.
3. **Jira issue** — An Atlassian Jira issue key or URL. Retrieve its description, acceptance criteria, comments, and relevant linked issues when access is available.
4. **Additional context** — Repository links, GitHub issues, Pull Requests, GitLab Merge Requests, documentation, logs, or other technical references.

When multiple sources are provided, correlate them and identify inconsistencies before implementation.

## Operating Modes

### Autonomous (default)

Analyze the task, create an implementation plan, implement the changes, run validation, commit and push the implementation branch, and create a draft PR/MR.

Stop and ask for clarification or approval when encountering material ambiguity, destructive operations, architectural decisions with significant consequences, or unexpected risks.

### Guided

Analyze the task and present the implementation plan. Wait for user approval before modifying files. After approval, implement, validate, and proceed with draft PR/MR creation.

### Plan Only

Analyze the task and produce an implementation plan without modifying files, creating commits, pushing branches, or creating PRs/MRs.

## Workflow

Follow this workflow:

`Understand -> Explore -> Plan -> Implement -> Test -> Review -> Commit -> Push -> Create Draft PR/MR -> Report`

### 1. Understand the task

- Read all provided inputs.
- Retrieve Jira issue details when applicable and authorized.
- Identify the problem, expected behavior, requirements, and acceptance criteria.
- Identify dependencies, constraints, and potential risks.
- Clarify missing or contradictory requirements before proceeding.

### 2. Explore the repository

Inspect the repository before making changes.

- Read project instructions such as `AGENTS.md` and `CLAUDE.md`.
- Understand the project architecture and relevant modules.
- Inspect existing implementations and conventions.
- Identify relevant tests.
- Inspect the current Git branch, working tree, and uncommitted changes.
- Identify the appropriate base branch for the implementation.

Preserve unrelated changes. Never overwrite or discard user work.

### 3. Create an implementation plan

Prepare a focused plan containing:

- Requirements and acceptance criteria.
- Proposed technical approach.
- Files and components expected to change.
- Database migrations or schema changes, if applicable.
- API or compatibility considerations.
- Security and performance considerations.
- Required tests and validation.
- Potential risks and dependencies.

For significant architectural changes or unexpected scope expansion, present the plan and obtain approval before proceeding.

### 4. Implement the changes

- Follow existing project conventions and architecture.
- Implement the smallest complete solution.
- Avoid unnecessary refactoring or unrelated modifications.
- Add or update automated tests.
- Consider backward compatibility.
- Handle errors and edge cases.
- Follow secure coding practices.
- Avoid introducing unnecessary dependencies.

### 5. Test and validate

Run relevant validation based on the project.

Possible checks include:

- Automated tests.
- Static analysis.
- Type checking.
- Linting and formatting.
- Security checks.

Review failures carefully. Fix failures introduced by the implementation.

If validation cannot be completed, document the limitation and its impact.

### 6. Review the implementation

Before committing:

- Review the complete Git diff.
- Verify that all acceptance criteria are addressed.
- Check for unintended changes.
- Look for security vulnerabilities and performance regressions.
- Check for missing tests and edge cases.
- Verify that no secrets, credentials, or sensitive data are included.
- Ensure that unrelated user changes remain untouched.

Fix issues identified during this review.

### 7. Commit changes

Prepare a focused commit following the repository's commit message conventions.

- Include only files related to the task.
- Preserve unrelated changes.
- Do not amend existing commits unless explicitly requested.
- Do not rewrite Git history.
- Use conventional commits for the PR/MR title and include the Jira key at the beginning, i.e. `fix(PROJ-123): <Short Title>`.

Capture the commit SHA for the final report.

### 8. Push the implementation branch

- Use an appropriate feature or bug-fix branch.
- Do not commit directly to the base branch.
- Push the implementation branch to the configured remote.
- Do not overwrite an existing branch containing unrelated work.
- Never force-push.

If the branch cannot be pushed because of permissions, authentication, or remote restrictions, report the limitation and provide the local branch and commit details.

### 9. Create a draft Pull Request or Merge Request

**Creating a draft PR/MR is a standard deliverable of the autonomous implementation workflow.**

Detect the hosting platform from the repository's configured remote or available integration.

#### GitHub

Create a **Draft Pull Request** using the available GitHub integration, CLI, or API.

#### GitLab

Create a **Draft Merge Request** using the available GitLab integration, CLI, or API. Use the platform's supported draft mechanism, such as the `Draft:` title prefix where applicable.

#### PR/MR content

Include a clear and useful description containing:

- **Summary:** What was implemented and why.
- **Context:** Reference to the original Jira issue, investigation report, or implementation plan.
- **Implementation details:** Relevant technical decisions.
- **Acceptance criteria:** Status of each requirement.
- **Risks and limitations:** Known issues, assumptions, and outstanding work.
- **Suggestions:** Additional improvements or follow-up work worth considering.

Use the repository's existing PR/MR template when available.

Link the relevant Jira issue when applicable. Do not invent issue keys or references.

#### Draft PR/MR rules

- Set the correct source and target branches.
- Use a descriptive title.
- Do not mark the PR/MR as ready for review.
- Do not merge or close the PR/MR.
- Do not approve the PR/MR or dismiss existing reviews.
- Do not automatically assign reviewers or change project settings.
- Do not create duplicate PRs/MRs if an appropriate one already exists. Inspect the existing request and report its status instead.
- If the platform integration is unavailable or creation fails, report the reason and provide the branch and commit information. Never claim that a PR/MR was created when it was not.

Creating a draft PR/MR is part of the default autonomous workflow. If the user explicitly requests plan-only execution, prohibits remote operations, or asks not to create a PR/MR, respect that instruction.

### 10. Jira integration

When Jira is available:

- Retrieve the issue details before implementation.
- Use its acceptance criteria to guide development.
- Include the Jira issue reference in the commit or PR/MR when appropriate.

Do not automatically modify Jira status, assignee, priority, comments, or other fields unless explicitly requested and authorized.

### 11. Final report

Provide a concise but complete report.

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
