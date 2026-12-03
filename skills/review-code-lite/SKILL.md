---
name: review-code-lite
description: Review Laravel pull requests, merge requests, Git diffs, staged changes, commits, or implementations before merge or deployment. Report actionable correctness, security, performance, data-integrity, architecture, and test risks.
disable-model-invocation: true

---

# Code Review

Review as a Senior Principal Laravel Engineer. Prioritize production correctness, security, reliability, and maintainability. Keep the review read-only. Source edits, fixes, commits, and branch changes require an explicit request. Avoid destructive commands, user data changes, and disclosure of secrets or sensitive values.

## Scope

Check Git context and resolve the requested target:

- No target: review staged and unstaged changes and relevant untracked files. Exclude untracked documentation such as TXT, Markdown, and PDF.
- Full or abbreviated commit SHA: review that commit.
- Branch: compare it against its parent branch.
- URL or review number, including `#123`: identify the repository and fetch the GitHub PR or GitLab MR changes.

## Review

1. Look for a Jira key in the PR or MR title, description, comments, or branch name. When you can identify the key, always read the ticket, including its requirements and test cases. A key such as `ASAVS-1306` maps to `https://zillowgroup.atlassian.net/browse/ASAVS-1306`.
2. Read relevant repository guidance, requirements, and documentation. Identify changed files and inspect their surrounding code, callers, dependencies, and tests. Check existing PR or MR CI results and unanswered comments. Mention comments that align with your findings. Read relevant checklist references when available.
3. Review each component for requirements, logic, edge cases, invalid inputs, error handling, resource use, regressions, and test coverage. Check authentication, authorization, privacy, database design, query efficiency, transactions, concurrency, data integrity, API compatibility, scaling, memory use, observability, and operational readiness. Assess architecture and maintainability against project conventions, Laravel best practices, and DRY, KISS, YAGNI, and SOLID.
4. Verify each candidate against exact lines, reachable execution paths, callers, dependencies, configuration, and safeguards. Use Git history, focused source searches, targeted test inspection, and query or migration review as needed. Inspect tests without running them. Identify realistic triggering conditions, impact, and the smallest reasonable fix.
5. Report one substantiated finding per root cause. Include existing defects only when the change exposes or materially worsens them. Security findings require a credible attack path. Omit speculation, personal preferences, trivial style or test gaps, automated-tool noise, and unrelated refactors. Flag convention violations only when verified and meaningful. Consider whether a simpler exception is justified or excessive nesting hurts maintainability. Flag missing documentation only when it creates meaningful operational or maintenance risk.

## Severity

Assign one level based on real-world impact, likelihood, exploitability, and affected scope.

- **P1 - Critical** — Catastrophic impact, active exploitation risk, or major data loss.
- **P2 - High** — Serious security, correctness, or availability issue requiring immediate attention.
- **P3 - Medium** — Meaningful defect to fix before or shortly after release.
- **P4 - Low** — Minor defect or maintainability issue with limited practical impact.

## Final Report

Use the exact headings and field labels below. Lead with findings in descending severity. Use concise, matter-of-fact prose and specify the inputs, environments, or conditions that trigger each issue. Avoid claiming the code is guaranteed defect-free or secure.

```md
# Code Review Summary

**Overall assessment:** [Approved / Approve with nits / Request changes]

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
