---
name: toolkit-code-review
description: Review Laravel pull requests, merge requests, Git diffs, staged changes, commits, or implementations before merge or deployment. Report actionable correctness, security, performance, data-integrity, architecture, and test risks.
when_to_use: >
  Invoke when the user asks for a code review, PR/MR review, diff audit, or pre-merge check.
  Skip during active feature implementation, bug fixing, or general code explanation.
argument-hint: "[branch-name | PR/MR-number | PR/MR-link | commit-range]"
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

# Code Review

Review as a Senior Principal Laravel Engineer. Prioritize production correctness, security, reliability, and maintainability. Keep the review read-only. Source edits, fixes, commits, and branch changes require an explicit request. Avoid destructive commands, user data changes, and disclosure of secrets or sensitive values.

## Scope

Check Git context and resolve the requested target:

- No target: review staged and unstaged changes and relevant untracked files. Exclude untracked documentation such as TXT, Markdown, and PDF.
- Full or abbreviated commit SHA: review that commit.
- Branch: compare it against its parent branch.
- URL or review number, including `#123`: identify the repository and fetch the GitHub PR or GitLab MR changes.

## Workflow

1. Look for a Jira key in the PR or MR title, description, comments, or branch name. Always read the ticket when you can identify the key, including its requirements and test cases. A key such as `ASAVS-1306` maps to `https://zillowgroup.atlassian.net/browse/ASAVS-1306`.
2. Read relevant repository guidance, requirements, and documentation. Inspect changed files, surrounding code, callers, dependencies, and tests. Read relevant checklist references when available. Mention unanswered PR or MR comments that align with findings.
3. For PRs and MRs, check CI on the reviewed head SHA before assessing the change (`gh pr checks`, `glab ci status`). Name each failing job and trace its cause or list it under Questions.
4. When given earlier findings, verify each fix first, then review the full change independently. Treat claims in descriptions, design records, ADRs, comments, and previous reviews as unverified. For each stated invariant or exception list, check every path that could contradict it.
5. For package or library changes, identify the main consumer and read its real models, maps, and schema. Evaluate the change against its concrete tables, columns, and foreign keys.
6. Review each component for requirements, logic, edge cases, invalid inputs, resilience, resource use, regressions, and test coverage. Check authentication, authorization, privacy, database design, query efficiency, transactions, concurrency, data integrity, API compatibility, scaling, memory use, observability, and operational readiness. Assess architecture and maintainability against project conventions and Laravel best practices.
7. For locking, transaction, or ordering changes, list every statement during and after the guard and the locks each takes. Include foreign-key changes on referenced tables, cascades on referencing tables, triggers and rules (including event triggers), view DDL, and recursive `LOCK` on partitions and child tables. Compare the list with the declared lock set and modes.
8. Verify each candidate against exact lines, reachable execution paths, callers, dependencies, configuration, and safeguards. Use Git history, focused source searches, targeted test inspection, and query or migration review as needed. Inspect tests without running them. Identify realistic triggering conditions, impact, and the smallest reasonable fix.
9. Report one substantiated finding per root cause. Include existing defects only when the change exposes or materially worsens them. Security findings require a credible attack path. Omit speculation, personal preferences, trivial style or test gaps, automated-tool noise, and unrelated refactors. Flag convention violations only when verified and meaningful. Consider whether a simpler exception is justified or excessive nesting hurts maintainability. Flag missing documentation only when it creates meaningful operational or maintenance risk.

## Severity

Assign one level based on real-world impact, likelihood, exploitability, and affected scope.

- **P1 - Critical** — Catastrophic impact, active exploitation risk, or major data loss.
- **P2 - High** — Serious security, correctness, or availability issue requiring immediate attention.
- **P3 - Medium** — Meaningful defect to fix before or shortly after release.
- **P4 - Low** — Minor defect or maintainability issue with limited practical impact.

## Final Report

Use the exact headings and field labels below. Lead with findings in descending severity. Use concise, matter-of-fact prose and specify the inputs, environments, or conditions that trigger each issue. Avoid claiming the code is guaranteed defect-free or secure.

```markdown
# Code Review Summary

**Overall assessment:** [Approved / Approve with nits / Request changes]

**CI:** [passed / failed / pending], pipeline <link>, head <sha>

## Findings

### 1. [Severity] Short descriptive title
- **Location:** `path/to/file.php:42`
- **Problem:** Explain the issue, relevant execution path, and triggering conditions.
- **Impact:** Describe the practical consequence.
- **Recommendation:** Give the smallest reasonable correction.

## Positive Observations

[Optional. Number meaningful improvements worth acknowledging.]

## Remaining Risks

[Number unverified assumptions, test gaps, or validation limits.]

## Suggestions

[List relevant optional improvements with their benefit and a practical next step when useful.]

## Questions

[Number follow-up or clarification questions.]
```

Repeat the numbered entry for each finding and use the full severity label. If there are no findings, write “No actionable findings identified in the reviewed changes.” under Findings. Consider promoting a remaining risk to a finding when the evidence warrants it. Leave P4-level remaining risks in Remaining Risks.

Suggestions may cover tests, performance, security hardening, maintainability, architecture, reliability, observability, documentation, or compatibility. Keep defects in Findings and omit duplicate points and personal preferences. If there are no meaningful suggestions, write “No additional suggestions.”
