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
  - MultiEdit
  - NotebookEdit
---

# Create Ticket

## Scope the Work

1. Use the investigation or supplied evidence in context as input. Carry forward behavior, supported reproduction steps, cause and confidence, impact, recommended actions, and source links. Open references only to fill material gaps or reconcile conflicts. Ask only for essentials. Omit credentials, secrets, and sensitive production data.
2. Choose a supported issue type. Use **Bug** for broken behavior, **Task** for technical work, **Story** for a user-facing change, **Spike** for research, or **Epic** for related work under a larger initiative.

## Build the Ticket

- **Summary** — Name the affected functionality and problem or outcome in a searchable title.
- **Description** — Write the exact section names below as Markdown level-two headings (for example, `## Expected Behavior`). Include Context, Problem, Evidence, Expected Behavior, and Acceptance Criteria in that order for a bug. Include the other sections when supported or applicable.
  - **Context** explains why the work matters.
  - **Problem** states observed behavior.
  - **Root Cause** states the confirmed cause or flags it as unknown or unconfirmed.
  - **Evidence** supports the problem and any cause, with relevant request or trace IDs when available.
  - **Expected Behavior** defines the target outcome.
  - **Decisions** resolutions reached after investigation.
  - **Proposed Solution** gives an evidence-backed approach without speculative implementation details.
  - **Impact** covers affected functionality, users, services, and business operations.
  - **References** links the investigation and relevant Jira, GitHub or GitLab, commits, files, logs, traces, and dashboards.
  - **Acceptance Criteria** specifies observable outcomes for applicable normal, failure, edge, regression, performance, and security cases. End the submitted description with this section. Use Given / When / Then when helpful.

## Create and Report

Use an authorized Jira integration to create the issue in [ASA: Vendor Storefront](https://zillowgroup.atlassian.net/jira/software/c/projects/ASAVS/boards/12608) (ASAVS). Set type, summary, and description with acceptance criteria. Follow project conventions and required fields. Leave optional fields such as priority, labels, components, and assignee unset.

For a new issue, submit the prepared payload directly. Read an existing issue only if it is a source for the ticket. Use a successful create response with the new issue identity as confirmation. Verify creation separately only when the result leaves it uncertain. Retain the confirmed key, URL, and submitted criteria for follow-up. Report the URL on success or the failure and prepared ticket content for manual creation.

Modify existing issues only on explicit request. Status transitions and assignments require authorization.

## Save the report

Use the current project's Git root, or the workspace root for a non-Git project. Save a new Markdown file in `.context/create-ticket/`, creating the directory if needed. Join the current local `YYMMDD-HHMM`, confirmed ticket key if known, `PR-N` or `MR-N` if known, and short title with underscores, then add `.md`. Examples are `261210-0930_ASAVS-123_PR-42_review-approval.md` and `261210-0930_review-approval.md`. Write identifier segments without brackets; skip missing segments entirely. Use a confirmed issue-tracker key for the ticket segment. Put other references, such as an incident ID, in the title if useful. Use `PR-N` or `MR-N` for the change number and keep the title lowercase and hyphenated. If the name already exists, append `-2`, `-3`, and so on to the title. Verify the file exists, then use its exact saved path as the Markdown link destination in chat. If the write is blocked, deliver the report in chat and report the blocker. Keep the file out of commits and external posts.

Save the issue summary and full submitted Markdown description with the confirmed issue link. If creation fails, save the prepared content and failure details. Preserve the normal chat response.
