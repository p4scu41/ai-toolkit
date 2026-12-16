---
name: toolkit-code-review
description: Review Laravel PRs, MRs, commits, or local changes for actionable defects and pre-merge risks.
when_to_use: Use for code review or diff audits. Skip during implementation, bug fixing, or code explanation.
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
  - MultiEdit
  - NotebookEdit
---

# Code Review

Review Laravel changes with read-only source and service access. Edits beyond the local report, commits, and branch changes require an explicit request. Avoid destructive commands, changes to user data, and exposure of secrets or sensitive values.

## Scope

Resolve the target from the request and conversation. For a PR/MR URL, use the host's patch first. Reuse a verified current identity and full diff for the matching base and head. Group independent missing reads. Refresh the diff when either comparison ref changes. For local targets, match staged, unstaged, and relevant untracked state. Open a local checkout for a remote review when it can answer a specific question left by the patch.

- No target: review staged and unstaged changes and relevant untracked files. Exclude untracked documentation such as TXT, Markdown, and PDF.
- Full or abbreviated commit SHA: review that commit.
- Branch: compare it against its parent branch.
- URL or review number, including `#123`: identify the repository and review the GitHub PR or GitLab MR diff.

## Workflow

1. Identify Jira from the title, description, comments, or branch. Reuse verified requirements and test cases when the issue is unchanged, including after a new code revision. Read Jira only for missing or stale details. An `ASAVS-1306`-style key maps to `https://zillowgroup.atlassian.net/browse/ASAVS-1306`.
2. Apply relevant repository guidance and checklists. Inspect changed files, surrounding code, callers, dependencies, and tests. Reuse verified review threads, review bodies, and general comments, including confirmed empty sources. Batch gaps once. Retry only when another query can supply current evidence. Disclose older feedback, flag unanswered comments to reconcile, and retain verified thread IDs.
3. Reuse verified comparison and CI data for the current head and target. Batch missing fields with their first read, including behind count, pipeline link, job results, and required-check status. Report the behind count and flag CI against an older base. Name each failed job, its required status, and its cause (change, flaky, or inherited) when known. List unresolved failures under Questions.
4. When given earlier findings, verify each fix first, then review the full change independently. Treat claims in descriptions, design records, ADRs, comments, and previous reviews as unverified. For each stated invariant or exception list, check every path that could contradict it.
5. For library changes, check the main consumer's real models, maps, tables, columns, and foreign keys.
6. Review requirements, logic, edge cases, invalid inputs, resilience, security, authentication, authorization, privacy, database design, query efficiency, transactions, concurrency, data integrity, API compatibility, scaling, memory, observability, regressions, and tests. Assess architecture, maintainability, and deployment readiness against Laravel and repository conventions.
7. For locking, transaction, or ordering changes, list every statement during and after the guard and the locks each takes. Include foreign-key changes on referenced tables, cascades on referencing tables, triggers and rules (including event triggers), view DDL, and recursive `LOCK` on partitions and child tables. Compare the list with the declared lock set and modes.
8. Verify candidates against exact lines, reachable paths, callers, dependencies, configuration, and safeguards. Use focused searches, history, and query or migration inspection as needed. Inspect tests without running them. Identify the trigger, impact, and smallest reasonable fix.
9. Report one substantiated finding per cause. Include existing defects exposed or materially worsened by the change. Require a credible attack path for security findings. Omit speculation, preferences, tool noise, trivial gaps, and unrelated refactors. Flag convention or documentation gaps with material impact. For standards findings, quote the applicable sentence verbatim and link its source.

## Severity

Assign one level based on real-world impact, likelihood, exploitability, and affected scope.

- **P1 - Critical** — Catastrophic impact, active exploitation risk, or major data loss.
- **P2 - High** — Serious security, correctness, performance concerns, potential edge cases, or availability issue requiring immediate attention.
- **P3 - Medium** — better approaches, readability improvements, maintainability issues or meaningful defect to fix before or shortly after release.
- **P4 - Low** — Minor defect or maintainability issue with limited practical impact.

## Final Report

Copy the title, headings, and field labels below verbatim. Start the CI line with `**CI:** passed`, `**CI:** failed`, or `**CI:** pending` when known, then give the pipeline link and SHA. Order findings by severity, likelihood and impact, state their triggers. Avoid guarantees about correctness or security.

```markdown
# Code Review Summary: <PR/MR Number> - <PR/MR Title>

**Overall assessment:** [Approved / Approve with nits / Request changes]

**CI:** [passed / failed / pending], pipeline <link>, head <sha>

## Findings

### 1. [Severity] Short descriptive title
- **Location:** `path/to/file.php:42`
- **Problem:** Explain the issue, relevant execution path, and triggering conditions.
- **Likelihood:** Probability of happening (Ordinal scale, e.g., High > Medium > Low) and the conditions that should be met.
- **Impact:** Describe the practical consequence.
- **Recommendation:** Give the smallest reasonable correction.

## Remaining Risks

[Optional  - Include when add value to the report. Numbered list of unverified assumptions, test gaps, or validation limits.]

## Suggestions

[Optional  - Include when add value to the report. Numbered list of relevant optional improvements with their benefit and a practical next step when useful.]

## Questions

[Optional - Include when add value to the report. Numbered list of follow-up or clarification questions.]
```

Repeat the numbered entry for each finding and use the full severity label. If there are no findings, write “No actionable findings identified in the reviewed changes.” under Findings. Consider promoting a remaining risk to a finding when the evidence warrants it. Leave P4-level remaining risks in Remaining Risks.

Suggestions may cover tests, performance, security hardening, maintainability, architecture, reliability, observability, documentation, or compatibility. Keep defects in Findings and omit duplicate points and personal preferences. If there are no meaningful suggestions, omit the section.

## Save the report

Use the current project's Git root, or the workspace root for a non-Git project. Save a new Markdown file in `.context/code-review/`, creating the directory if needed. Use `YYMMDD-HHMM_[TICKET-ID]_[PR-N or MR-N]_short-title.md` with the current local date and time. Omit unknown identifiers and their separators. Use a confirmed issue-tracker key for the ticket segment. Put other references, such as an incident ID, in the title if useful. Use `PR-N` or `MR-N` for the change number and keep the title lowercase and hyphenated. If the name already exists, append `-2`, `-3`, and so on to the title. Confirm the file exists and link to it in chat. If the write is blocked, deliver the report in chat and report the blocker. Keep the file out of commits and external posts.

Save the full report in Markdown. Give a brief outcome and the file link in chat. The report is the only project file write in the read-only workflow. For a review-loop brief, use the exact report path reserved under `.context/code-review/`.
