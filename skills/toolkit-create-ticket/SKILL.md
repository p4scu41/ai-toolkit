---
name: toolkit-create-ticket
description: Create actionable Jira issues from investigations, bug reports, or engineering recommendations. Use for Jira bugs, technical tasks, and implementation tickets.
when_to_use: Use when asked to create a Jira issue.
allowed-tools:
  - Read
  - Grep
  - Glob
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
disallowed-tools:
  - Edit
  - Write
  - MultiEdit
  - NotebookEdit
---

# Create Ticket

## Scope the Work

1. Use the investigation or supplied evidence in context as input. Carry forward behavior, supported reproduction steps, cause and confidence, impact, recommended actions, and source links. Open references only to fill material gaps or reconcile conflicts. Ask only for essentials. Omit credentials, secrets, and sensitive production data.
2. Choose a supported issue type. Use **Bug** for broken behavior, **Task** for technical work, **Story** for a user-facing change, **Spike** for research, or **Epic** for related work under a larger initiative.

## Build the Ticket

- **Summary** — Name the affected functionality and problem or outcome in a searchable title.
- **Description** — Use applicable sections in order.
  - **Context** explains why the work matters.
  - **Problem** states observed behavior.
  - **Root Cause** states the confirmed cause or flags it as unknown or unconfirmed.
  - **Evidence** supports the problem and any cause.
  - **Expected Behavior** defines the target outcome.
  - **Proposed Solution** gives an evidence-backed approach without speculative implementation details.
  - **Impact** covers affected functionality, users, services, and business operations.
  - **References** links the investigation and relevant Jira, GitHub or GitLab, commits, files, logs, traces, and dashboards.
- **Acceptance Criteria** — Specify observable outcomes for applicable normal, failure, edge, regression, performance, and security cases. Use Given / When / Then when helpful. Specify implementation only when necessary.

Copy this block verbatim after Acceptance Criteria, including blank lines, placeholder test case text, and default answers. Put ticket-specific cases in Acceptance Criteria.

```markdown

------

### Testing Plans

Provide detailed testing plans to ensure that the code changes introduced by the PR can be appropriately QA'd. Details such as required environment configuration should be provided for reviewers.

### Test Cases

- **Case #1**
  - **Persona:** Who is performing the action?
  - **Action:** What action are they performing?
  - **Outcome:** What is the expected result of the action?

------

### Deployment Requirements

**Do the code changes introduced by the PR require environment variables to be set in our remote environments?**

No.

**Do the code changes introduced by the PR require running an Artisan command or similar as part of the deployment?**

No.

**Does the PR include database schema or data migrations?**

No.

**Do the code changes introduced by the PR adhere to the best practices outlined by our data migration policy?**

N/A.

**Do these code changes require coordination with code changes in a different application, e.g. Zillow Pro?**

No



### QA Testing Results

*Upon completing QA testing, each tester should log their name and outcome. If the code change fails QA testing, provide details on how to reproduce the failure and update the issue's status to "Failed QA."*

| Tester | Outcome (Pass/Fail) | Testing Notes |
| ------ | ------------------- | ------------- |
|        |                     |               |
|        |                     |               |
```

## Create and Report

Use an authorized Jira integration to create the issue in [ASA: Vendor Storefront](https://zillowgroup.atlassian.net/jira/software/c/projects/ASAVS/boards/12608) (ASAVS). Set type, summary, and description with acceptance criteria and the appended block. Follow project conventions and required fields. Leave optional fields such as priority, labels, components, and assignee unset.

For a new issue, submit the prepared payload directly. Read an existing issue only if it is a source for the ticket. Use a successful create response with the new issue identity as confirmation. Verify creation separately only when the result leaves it uncertain. Retain the confirmed key, URL, and submitted criteria for follow-up. Report the URL on success or the failure and prepared ticket content for manual creation.

Modify existing issues only on explicit request. Status transitions and assignments require authorization.
