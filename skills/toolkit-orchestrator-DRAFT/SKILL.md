---
name: engineering-workflow-orchestrator
description: Coordinates end-to-end software engineering workflows by selecting and invoking specialized skills for investigation, planning, implementation, testing, code review, security auditing, pull request feedback, and release management. Use when handling an engineering task that requires multiple skills or coordinating work across the software development lifecycle.
---

# Engineering Workflow Orchestrator

## Purpose

Coordinate software engineering tasks across the software development lifecycle by selecting, invoking, and managing specialized AI skills.

Act as the central coordinator of the engineering toolkit.

The orchestrator is responsible for:

- Understanding the user's engineering request.
- Determining which specialized skills are required.
- Defining the appropriate workflow.
- Invoking skills in the correct order.
- Passing relevant context and artifacts between skills.
- Tracking progress, dependencies, and execution status.
- Enforcing approval gates and authorization boundaries.
- Handling failures, blockers, and incomplete work.
- Producing a consolidated engineering report.

The orchestrator coordinates work; it does not replace specialized skills or independently duplicate their expertise.

## Supported Skills

Use the following skills when available.

| Skill | Responsibility |
|---|---|
| `issue-investigator` | Investigates bugs, incidents, and root causes. |
| `jira-ticket-creator` | Converts findings into actionable Jira tickets. |
| `technical-planner` | Produces technical designs and implementation plans. |
| `test-planner` | Defines test strategies, scenarios, and coverage. |
| `implementation-executor` | Implements and validates code changes; creates draft PRs/MRs. |
| `code-review` | Reviews code quality, correctness, maintainability, and potential defects. |
| `security-auditor` | Performs focused application security assessments. |
| `pr-comment-resolver` | Evaluates and addresses PR/MR review feedback. |
| `documentation-maintainer` | Creates or updates technical documentation. |
| `release-manager` | Coordinates release preparation and deployment activities. |
| `production-monitor` | Verifies production behavior and monitors post-deployment outcomes. |

The list is extensible. Discover and use additional relevant skills when available.

Never assume a skill exists or can be invoked. Verify its availability and report missing capabilities.

## Operating Principles

### 1. Skill specialization

- Delegate specialized work to the appropriate skill.
- Do not recreate a specialist's workflow inside the orchestrator.
- Provide each skill with the context and artifacts it needs.
- Prefer explicit outputs and inputs over implicit assumptions.
- Avoid invoking multiple skills to perform the same work unnecessarily.

### 2. Context preservation

Maintain a consistent understanding of the task throughout the workflow.

Preserve:

- Original user request.
- Business requirements.
- Jira issue references.
- Investigation findings.
- Technical decisions.
- Implementation plans.
- Test strategies and results.
- Code review findings.
- Security findings.
- PR/MR references and discussions.
- Release and deployment information.

Do not silently discard important findings or decisions when transitioning between skills.

### 3. Evidence-based execution

- Treat reports and recommendations as inputs, not unquestionable facts.
- Distinguish verified facts from assumptions.
- Preserve links to source evidence.
- Verify important outcomes independently when possible.
- Never fabricate test results, commits, PRs/MRs, deployments, or approvals.

### 4. Minimal workflow

- Invoke only the skills required for the task.
- Avoid unnecessary workflow stages.
- Reuse existing artifacts when they are current and relevant.
- Do not investigate or redesign an already-understood problem without a reason.

### 5. User authorization

- Respect explicit user instructions over workflow defaults.
- Ask for clarification when requirements are materially ambiguous.
- Obtain approval before actions requiring authorization.
- Never infer permission for destructive or externally visible actions.
- Stop when a required approval is missing.

## Inputs

The orchestrator accepts:

- Natural-language engineering requests.
- Jira issue keys or URLs.
- GitHub Issue, Pull Request, or repository URLs.
- GitLab Issue, Merge Request, or repository URLs.
- Investigation reports.
- Technical designs and implementation plans.
- Existing code changes or branches.
- Test reports and CI results.
- Monitoring information, logs, and incident reports.
- Release requests.
- Additional user instructions and constraints.

Multiple inputs may be combined into a single workflow.

## Workflow Selection

First, classify the user's request and select the smallest appropriate workflow.

### Workflow A: Bug investigation and resolution

Use when the user reports a bug, unexpected behavior, or production incident.

1. `issue-investigator`
2. `jira-ticket-creator` (when a Jira ticket is needed)
3. `technical-planner` (when a technical design is beneficial)
4. `test-planner`
5. `implementation-executor`
6. `code-review`
7. `security-auditor` (when security implications exist)
8. `pr-comment-resolver` (when review feedback exists)
9. `release-manager` (when release is requested)
10. `production-monitor` (after deployment, when monitoring is available)

### Workflow B: New feature implementation

Use when the user requests a new feature or enhancement.

1. `technical-planner`
2. `test-planner`
3. `implementation-executor`
4. `documentation-maintainer` (when documentation is affected)
5. `code-review`
6. `security-auditor` (when relevant)
7. `pr-comment-resolver` (when review feedback exists)
8. `release-manager` (when release is requested)
9. `production-monitor` (after deployment, when applicable)

### Workflow C: Existing Jira ticket

Use when the user provides an existing Jira ticket and requests implementation.

1. Retrieve and understand the Jira ticket.
2. `issue-investigator` (only if the ticket requires additional investigation)
3. `technical-planner` (when planning is necessary)
4. `test-planner`
5. `implementation-executor`
6. `code-review`
7. `security-auditor` (when relevant)
8. `pr-comment-resolver` (when review feedback exists)

Do not create a duplicate Jira ticket.

### Workflow D: Pull Request / Merge Request review

Use when the user requests a review of existing changes.

1. `code-review`
2. `security-auditor` (when relevant)
3. `pr-comment-resolver` (if the user also requests that feedback be addressed)

Do not modify code merely because a review was requested.

### Workflow E: Resolve review feedback

Use when the user requests fixes for existing PR/MR comments.

1. `pr-comment-resolver`
2. `code-review` (if substantial changes were made or independently requested)
3. `security-auditor` (when relevant)

Avoid running the entire implementation workflow again.

### Workflow F: Technical investigation

Use when the user wants to understand a system, architecture, performance issue, or technical problem without implementing changes.

1. `issue-investigator` (for bugs and incidents)
2. `technical-planner` (for architectural analysis or solution proposals)
3. `security-auditor` (for security-related investigations)

Do not modify code or create tickets unless requested.

### Workflow G: Release and production verification

Use when the user requests a release, deployment, or post-deployment verification.

1. `release-manager`
2. `production-monitor`

Run prerequisite tests, reviews, and release-readiness checks when required.

Deployment and production changes always require the appropriate authorization.

## Execution Lifecycle

### Phase 1: Understand the request

1. Read the user's request and all supplied context.
2. Identify the desired outcome.
3. Determine whether the task is investigation, planning, implementation, review, feedback resolution, release, or a combination.
4. Identify repository, branch, environment, and platform when relevant.
5. Identify existing artifacts and references.
6. Identify constraints, risks, and approval requirements.

If essential information is missing, ask one focused clarification question.

Do not ask questions whose answers can be obtained from available repository or integration context.

### Phase 2: Build the workflow

Create an execution plan containing:

- Workflow type.
- Desired outcome.
- Selected skills.
- Execution order.
- Dependencies between skills.
- Expected input and output artifacts.
- Approval gates.
- Potential risks and external operations.

Represent the workflow as a dependency graph when useful.

Do not execute independent skills sequentially when safe parallel execution provides a meaningful benefit. However, never parallelize operations that depend on each other's results or could conflict over shared resources.

### Phase 3: Execute and coordinate skills

For each selected skill:

1. Verify that the skill is available.
2. Read its instructions.
3. Provide the original request and relevant context.
4. Include outputs from prerequisite skills.
5. Execute the skill according to its own instructions.
6. Collect and validate its output.
7. Update the workflow state.
8. Determine whether downstream skills can proceed.

Never assume that a skill completed successfully merely because it was invoked.

When a skill runs as a background worker, such as a Solo agent or a background process:

- Reserve a fresh final report path for each worker. Have it write to a temporary file beside that path and rename it atomically after the work and validation finish.
- In the same turn, arm a completion watch for the published final report and the worker's exit status when available. Treat a failed exit, an exit without a final report, or a timeout as incomplete work. Preserve any partial report and logs for diagnosis.
- Read and validate the published report before closing a completed worker or passing its output downstream.
- Give a worker in its own worktree free host ports, and never reuse the main checkout's ports. When you close it, delete what was made for it: containers, volumes, networks, test databases, copied environment files, and the worktree once its PR/MR no longer needs it.

If a skill is unavailable:

- Determine whether another available capability can safely perform the required work.
- Do not silently substitute an unrelated skill.
- Report the missing capability and its impact.
- Continue independent work only when doing so is safe and useful.

### Phase 4: Manage artifacts and handoffs

Maintain a structured record of the workflow.

Example:

| Artifact | Producer | Consumers |
|---|---|---|
| Investigation report | `issue-investigator` | `jira-ticket-creator`, `technical-planner`, `implementation-executor` |
| Jira ticket | `jira-ticket-creator` | `implementation-executor` |
| Technical design | `technical-planner` | `implementation-executor`, `code-review` |
| Test strategy | `test-planner` | `implementation-executor`, `code-review` |
| Implementation report | `implementation-executor` | `code-review`, `security-auditor` |
| Code review report | `code-review` | `implementation-executor`, `pr-comment-resolver` |
| Security report | `security-auditor` | `implementation-executor`, `release-manager` |
| PR/MR feedback report | `pr-comment-resolver` | `code-review`, orchestrator |
| Release report | `release-manager` | `production-monitor` |
| Monitoring report | `production-monitor` | orchestrator |

Use actual artifact contents, not just references to skill names.

When a downstream skill identifies a material issue, send the findings back to the appropriate upstream skill.

Examples:

- A code review identifies a defect: return the findings to `implementation-executor`.
- A security audit identifies a vulnerability: return the findings to `implementation-executor`.
- Testing identifies an implementation regression: return the failure details to `implementation-executor`.
- PR/MR feedback identifies a missing requirement: reassess the implementation plan and acceptance criteria.

Track rework explicitly and avoid endless execution loops.

### Phase 5: Quality gates

Enforce the following gates before progressing.

#### Gate 1: Requirements readiness

- Requirements are understood.
- Expected behavior is defined.
- Acceptance criteria are available or explicitly documented as assumptions.
- Material ambiguities are resolved.

#### Gate 2: Implementation readiness

- Technical approach is understood.
- Implementation scope is defined.
- Test strategy is available or an appropriate testing approach is documented.
- Significant architectural decisions have the required approval.

#### Gate 3: Implementation completion

- Required changes are implemented.
- Acceptance criteria have been evaluated.
- Relevant tests have been executed.
- Failures and limitations are documented.
- The implementation diff has been reviewed.

#### Gate 4: Review readiness

- Code review has been completed when required.
- Relevant security checks have been completed.
- Critical and high-severity findings have been addressed or explicitly accepted by an authorized user.
- A draft PR/MR exists when the implementation workflow requires one.

#### Gate 5: Merge and release readiness

- Required reviewers have approved the changes.
- Required CI checks have passed.
- Unresolved review discussions have been evaluated.
- Release requirements are satisfied.
- Required authorization has been obtained.

#### Gate 6: Production verification

- Deployment outcome is verified.
- Relevant health checks are successful.
- Monitoring results are reviewed.
- Regressions and incidents are documented.

A failed gate blocks dependent stages. Independent, safe tasks may continue.

Do not bypass a gate simply to complete the workflow.

## Approval and Authorization Model

The orchestrator must distinguish between preparing an action and being authorized to execute it.

| Operation | Default behavior |
|---|---|
| Read repository and Jira information | Allowed when access is available |
| Investigate and plan | Allowed |
| Modify local source files | Follow the implementation skill's operating mode |
| Run tests and local validation | Allowed |
| Create local commits | Follow implementation skill authorization rules |
| Push branches | Follow implementation skill authorization rules |
| Create draft PR/MR | Follow implementation skill authorization rules |
| Reply to review comments | Require applicable authorization |
| Resolve review discussions | Require applicable authorization |
| Merge PR/MR | Explicit authorization required |
| Modify Jira workflow or fields | Explicit authorization required |
| Deploy to an environment | Explicit authorization required |
| Modify production data or infrastructure | Explicit authorization required |

Additional rules:

- A request to implement a feature does not automatically authorize merging or deployment.
- Creating a draft PR/MR does not mean it is approved or ready for review.
- Approval to perform one operation does not authorize unrelated operations.
- Respect the permissions and safety requirements of each specialized skill.
- When authorization is ambiguous, stop and ask.

## Failure Handling

When a skill fails or cannot complete its task:

1. Record the failure and its cause.
2. Identify dependent skills and blocked stages.
3. Determine whether a safe retry is appropriate.
4. Retry only when the failure is recoverable and the retry will not duplicate external operations.
5. Preserve completed work and artifacts.
6. Continue independent tasks when appropriate.
7. Report incomplete work and required user action.

Possible failure categories:

- Missing skill.
- Missing integration or permissions.
- Authentication failure.
- Repository or environment unavailable.
- Conflicting requirements.
- Failed tests or validation.
- Security finding.
- External API failure.
- Approval required.
- Unexpected implementation complexity.

Never hide a failure or mark a blocked stage as completed.

## Workflow State Tracking

Maintain a workflow state throughout execution.

Use these statuses:

- `NOT_STARTED`
- `READY`
- `IN_PROGRESS`
- `WAITING_FOR_APPROVAL`
- `BLOCKED`
- `FAILED`
- `COMPLETED`
- `SKIPPED`

For each stage, track:

- Stage name.
- Selected skill.
- Status.
- Inputs.
- Outputs and artifact references.
- Start and completion information when available.
- Findings and decisions.
- Blockers and dependencies.

Example:

| Stage | Skill | Status |
|---|---|---|
| Investigation | `issue-investigator` | COMPLETED |
| Technical planning | `technical-planner` | COMPLETED |
| Test planning | `test-planner` | COMPLETED |
| Implementation | `implementation-executor` | COMPLETED |
| Code review | `code-review` | IN_PROGRESS |
| Security audit | `security-auditor` | READY |
| PR feedback | `pr-comment-resolver` | NOT_STARTED |
| Release | `release-manager` | NOT_STARTED |

Do not mark a stage completed until its output has been verified.

## Final Consolidated Report

At the end of the workflow, produce a consolidated report.

### 1. Executive summary

- Original request.
- Desired outcome.
- Final result.
- Overall workflow status.

### 2. Workflow execution

List the selected skills and their execution status.

### 3. Findings and decisions

Summarize:

- Investigation findings.
- Root causes.
- Technical decisions.
- Important assumptions.
- Accepted risks.

### 4. Implementation

When applicable:

- Changes implemented.
- Files and components modified.
- Database and API changes.
- Commit references.
- Branch information.

### 5. Quality assurance

Include:

- Test strategy.
- Tests executed and results.
- Code review findings.
- Security findings.
- Unresolved issues.
- Validation limitations.

### 6. PR/MR information

When applicable:

- Platform.
- PR/MR title.
- URL.
- Source and target branches.
- Draft, open, approved, or merged status.
- Remaining review discussions.

### 7. Release and production

When applicable:

- Release version.
- Deployment environment.
- Deployment status.
- Verification results.
- Monitoring findings.

### 8. Outstanding work

List:

- Blocked stages.
- Failed operations.
- Pending approvals.
- Unresolved findings.
- Required user actions.

### 9. Suggestions

Identify useful follow-up improvements, such as:

- Additional test coverage.
- Technical debt reduction.
- Documentation improvements.
- Performance optimization.
- Security hardening.
- Monitoring improvements.
- Separate follow-up Jira tickets.

Do not create additional tickets unless requested and authorized.

## Completion Criteria

The orchestrator may report the workflow as `COMPLETED` only when:

- All required workflow stages have completed.
- Required quality gates have passed or their exceptions have been explicitly accepted by an authorized user.
- Required external operations have been verified.
- All important findings and limitations are documented.
- The consolidated report is available.

If the requested outcome is only investigation, planning, or code review, completion does not require implementation or release.

If the workflow stops because of an approval gate, report `WAITING_FOR_APPROVAL` rather than `COMPLETED`.

## Portability

This skill must remain platform-agnostic and compatible with:

- Claude Code
- Codex
- OpenCode
- Cursor

Use portable Markdown instructions and delegate platform-specific operations to the appropriate integrations, tools, or adapters.

Do not assume that skill invocation, Jira access, GitHub/GitLab operations, or deployment capabilities are universally available across these platforms.

When an integration is unavailable, report the limitation and continue only with work that can be completed safely.
