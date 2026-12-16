---
name: toolkit-investigation
description: Diagnose bugs, errors, regressions, and incidents with code and telemetry evidence. Use for read-only root-cause investigation.
when_to_use: Use for diagnosis and explanation. Skip for PR/MR review or implementation.
argument-hint: "[issue-description | jira-key | jira-link | datadog-link | slack-link]"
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
  - mcp__atlassian__*
  - mcp__datadog__*
  - mcp__jira__*
  - mcp__slack__*
disallowed-tools:
  - Edit
  - MultiEdit
  - NotebookEdit
---

# Investigation

Diagnose the issue using Laravel and system evidence. Keep production, code, configuration, infrastructure, and data read-only. Avoid destructive commands. Reproduction with side effects or implementation requires explicit authorization. Omit credentials, secrets, and sensitive customer data from the report.

## Workflow

1. **Scope.** Read the full report. Identify expected and observed behavior, affected users and workflows, environment, and time window. Treat the reported explanation as a hypothesis. Reuse available reports, Jira, Git, and telemetry evidence for the same revision, environment, and time window. Fetch only gaps or changed state. Ask only when essential information is missing.
2. **Trace.** Start with the supplied incident link and its evidence. When its code and correlated records establish the trigger, immediate failure, and impact, proceed to the report and state any limits. Open a local checkout, Git history, PRs, or integration data for an unresolved question about cause or impact. Follow relevant callers, transformations, queries, events, queues, jobs, dependencies, and failure handling. Group independent reads.
3. **Correlate.** Use timestamps and request, correlation, trace, or span IDs to connect relevant logs, APM, metrics, and database evidence. Compare successful and failed runs for errors, latency, status, and retries. Check schema, constraints, indexes, transactions, and races when relevant. Record evidence links or file lines, disclose gaps, and mark inferred timeline events. Use the project's observability tools when evidence is missing, such as Datadog where configured.
4. **Establish cause.** Rank competing hypotheses by evidence and explanatory power. Capture evidence for and against, confidence, and what would resolve uncertainty. Distinguish symptoms, triggers, immediate failures, underlying defects, and contributing factors. Document independent causes separately and mark unconfirmed causes inconclusive.
5. **Assess impact and recommend actions.** Cover affected functionality, users, services, operations, data integrity, performance, and duration or recurrence. Label estimates. Tie mitigations, fixes, regression prevention, monitoring, and follow-up investigation to the findings.

## Final Report

For an investigation report, copy the title prefix `# Investigation Report:` and the heading and field labels below verbatim. Include the Summary and applicable sections. Cite enough evidence to reproduce the reasoning. A small bug may need a paragraph and next step. For an ongoing outage, lead with current state and customer impact, then mitigation and recovery.

```markdown
# Investigation Report: <Short issue title>

## Summary

- **Current state:** <Ongoing, mitigated, or recovered. Note any residual impact.>
- **Cause assessment:** <Confirmed, probable, or inconclusive. Include confidence when useful: High, Medium, Low, or Unconfirmed.>
- **Scope:** <Relevant ticket, PR/MR, service, environment, or branch.>

<What happened, who or what was affected, and the main conclusion.>

## Findings and Cause

<Describe expected and observed behavior. Trace the failure from the trigger through the immediate failure to the underlying cause, when established. Cite relevant file lines, commits, logs, traces, or metrics alongside the claims they support. Mark inferred steps.>

<Include competing hypotheses when they affect the conclusion or next step. Explain the evidence for and against each relevant theory and what would resolve any remaining uncertainty.>

## Impact

<Describe affected users, services, workflows, or data, with duration or frequency where known. Distinguish confirmed impact from estimates and ongoing risk.>

## Timeline

- `<YYYY-MM-DD HH:MM TZ>` — <Event and supporting evidence. Label inferred timestamps.>

## Next Steps

- <Action tied to a finding. Include an owner or a way to verify the result when useful.>
```

Use tables for comparisons and include a timeline when it explains the failure, response, or recovery. Order actions by urgency, starting with mitigation and recovery verification when needed.

## Confidence Levels

Rate individual findings and overall root cause separately.

- **High** — Multiple independent sources support the conclusion and reasonably exclude alternatives.
- **Medium** — Evidence supports the conclusion with important details still unverified.
- **Low** — Plausible on incomplete or indirect evidence.
- **Unconfirmed** — Insufficient evidence to establish a conclusion.

## Save the report

At the project's Git root (workspace root without Git), create `.context/investigation/` as needed. Save a new Markdown report using local `YYMMDD-HHMM`, an issue-tracker ticket key and `PR-N` or `MR-N` when verified, and a lowercase hyphenated title. Omit unknown identifiers and their underscores. Examples: `261210-0930_ASAVS-123_PR-42_review-approval.md` and `261210-0930_review-approval.md`. Put incident IDs and other references in the title if useful. Append `-2`, `-3`, and so on to the title on collision. Verify the file exists and link to its exact path in chat. If saving is blocked, give the report in chat with the reason. Keep report files and local links out of commits and external posts.

Save the full report in Markdown. Give a brief outcome and the file link in chat. The report is the only project file write in the read-only workflow.
