---
name: toolkit-workflow
description: >
  Orchestrate multi-step engineering workflows across the toolkit skills (investigate ->
  ticket, implement -> test-plan -> review, or triage -> resolve-comments). Use when asked
  to run an end-to-end engineering workflow combining multiple toolkit phases. Do NOT invoke
  for single-step tasks handled directly by an individual toolkit skill.
when_to_use: >
  Invoke when the user explicitly asks to run a chained or end-to-end engineering workflow
  (e.g., "investigate and create a Jira ticket" or "implement this and generate a QA plan").
argument-hint: "[investigate-to-ticket | deliver | review-and-resolve] [target]"
---

----

<!-- This part must be in AGENTS.md -->

## Engineering Toolkit Skills

Use these specialized skills based on the user's intent — do not mix read-only analysis with code changes:

| User Intent | Skill to Invoke | Mode / Key Guardrail |
| :--- | :--- | :--- |
| Diagnose a bug, error, or incident root cause | `toolkit-investigation` | Read-only; produces evidence-backed report |
| File a Jira ticket from findings or a bug report | `jira-ticket-creator` | Pauses for approval before creating ticket |
| Build a feature, fix a bug, or execute a plan | `toolkit-implement` | Writes code, runs tests, opens Draft PR/MR |
| Generate a manual QA plan or test cases | `toolkit-test-plan` | Read-only; reuses `toolkit-implement` context |
| Review a branch, diff, GitHub PR, or GitLab MR | `code-review` | Forked read-only audit; never edits code |
| Address, triage, or reply to PR/MR review comments | `toolkit-resolve-comments` | Pauses at gate before editing or replying |

### Chaining Conventions
- **Incident / Bug Triage:** `toolkit-investigation` -> `jira-ticket-creator`
- **Feature / Fix Delivery:** `toolkit-implement` -> `toolkit-test-plan` -> `code-review`
- **Review Follow-Up:** `toolkit-resolve-comments` -> `toolkit-test-plan` (if behavior changed)

----

# Engineering Toolkit Orchestrator

Coordinate sequential execution of the toolkit skills while preserving every skill's safety gates and approval checkpoints.

## Supported Pipelines

### 1. `investigate-to-ticket` (Bug / Incident Triage)
1. Run **`toolkit-investigation`** on the reported issue or error.
2. Pass the resulting Investigation Report into **`jira-ticket-creator`** to draft the Jira issue.
3. Pause at `jira-ticket-creator`'s approval gate before creating the ticket.

### 2. `deliver` (End-to-End Feature / Fix Delivery)
1. Run **`toolkit-implement`** to plan, implement, test, and open a Draft PR/MR.
2. Run **`toolkit-test-plan`** inline using the `toolkit-implement` output and git diff to generate the QA testing plan.
3. *(Optional)* Run **`code-review`** for an isolated self-audit of the resulting diff.

### 3. `review-and-resolve` (PR/MR Feedback Loop)
1. Run **`toolkit-resolve-comments`** on the target PR/MR through its triage and Approval Checkpoint.
2. After approved fixes are applied and validated, run **`toolkit-test-plan`** if any user-facing behavior or edge cases changed.

## Orchestration Rules
- **Respect every gate:** Never bypass approval checkpoints in `jira-ticket-creator`, `toolkit-implement` (`Guided` mode), or `toolkit-resolve-comments`.
- **Pass structured outputs forward:** Reuse the `Final Report` from each completed step as primary input for the next step rather than re-fetching unchanged data.
- **Stop on blockers:** If an investigation is `Inconclusive` or tests fail during implementation, pause and report the blocker instead of advancing blindly.
