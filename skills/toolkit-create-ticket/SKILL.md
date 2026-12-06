---
name: toolkit-create-ticket
description: Creates well-structured Atlassian Jira tickets based on software investigations, bug reports, root cause analyses, technical findings, and engineering recommendations. Use when asked to convert investigation results into Jira issues, create bug tickets, technical tasks, or implementation tickets.
when_to_use: >
  Use when asked to convert investigation results into Jira issues, create bug tickets, technical tasks, or implementation tickets.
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

Turn investigation findings, bug or incident reports, and engineering recommendations into actionable Jira work. Use available context and ask only for information essential to a valid ticket.

## Scope the Work

1. Read the available report and references. Extract expected and actual behavior, evidence, cause and contributing factors, impact, corrective and preventive actions, and open questions. Preserve links and distinguish facts from hypotheses. Keep unconfirmed causes explicit and describe the investigation or resolution still needed. Use only supported technical details, reproduction steps, and impact. Keep credentials, secrets, and sensitive production data out of the ticket.
2. Choose a type supported by the target project, use:
  - **Bug** for broken existing behavior
  - **Task** for standalone technical work
  - **Story** for a user-facing capability or enhancement
  - **Spike** for research needed before implementation
  - **Epic** for a larger initiative with related issues

## Build the Ticket

- **Summary** — Write a concise, searchable title naming the affected functionality and the problem or intended outcome.
- **Description** — Use applicable sections in order.
  - **Context** explains why the work matters.
  - **Problem** states observed behavior.
  - **Root Cause** states the confirmed cause or flags it as unknown or unconfirmed.
  - **Evidence** supports the problem and any cause.
  - **Expected Behavior** defines the target outcome.
  - **Proposed Solution** gives an evidence-backed approach without speculative implementation details.
  - **Impact** covers affected functionality, users, services, and business operations.
  - **References** links the investigation and relevant Jira, GitHub or GitLab, commits, files, logs, traces, and dashboards.
- **Acceptance Criteria** — Specify observable, unambiguous outcomes supported by the investigation and intended solution. Cover normal, failure, edge, and regression cases and relevant performance or security expectations. Use Given / When / Then when helpful. Specify implementation only when necessary.

Append this block after Acceptance Criteria exactly as written.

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

Use an authorized Jira integration, MCP server, or Atlassian connector to create the issue in the project for [ASA: Vendor Storefront](https://zillowgroup.atlassian.net/jira/software/c/projects/ASAVS/boards/12608) (ASAVS). Follow the project's conventions and required fields. Set the issue type, summary, and description with its acceptance criteria and appended block. Leave priority, labels, components, assignee, and other additional fields unset.

Capture the returned issue key and URL and verify creation in Jira. On success, report the Jira URL. On failure, explain what happened and provide the prepared ticket content for manual creation. Claim success only after Jira confirms it.

Modify existing issues only on explicit request. Status transitions and assignments require authorization.
