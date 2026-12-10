# toolkit-review-loop

Run code reviews on GitHub PRs and GitLab MRs through review agents in Solo, and post each verdict under your account by one fixed rule.

- One read-only `toolkit-code-review` agent per PR writes a report. Codex is the default agent.
- The orchestrating session reads the report, then approves or requests changes.
- A watcher script polls the forge and raises events for new, changed and merged PRs.

## How it works

```mermaid
flowchart LR
  W[watch-prs.sh] -- NEW / CHANGED --> O[Orchestrator]
  O -- spawn_agent --> A[Review agent in Solo]
  A -- report --> R[.context/code-review/]
  W -- REPORT --> O
  O -- read --> R
  O -- summary --> S[.context/review-loop/]
  O -- APPROVE or REQUEST_CHANGES --> F[GitHub / GitLab]
  W -- CIDONE --> O
  W -- MERGED --> O
  O -- close_process --> A
```

1. The watcher finds a PR that needs a review and exits with an event.
2. The orchestrator starts a review agent with a brief from `references/briefs.md`.
3. The agent writes its report to the reserved file under `.context/code-review/`.
4. The orchestrator applies the posting rule and posts the review.
5. On new commits, the orchestrator closes the old agent and starts a re-review.
6. On merge, it closes the PR's agents.

## Requirements

| Tool | Use |
|---|---|
| Solo MCP | Starts and closes the review agents. |
| `toolkit-code-review` skill | What each agent follows. |
| `git`, `jq`, bash 3.2+ | The watcher. |
| `gh`, logged in | GitHub projects. |
| `glab`, logged in to the host | GitLab projects. |

Add `.context/` to the project's `.gitignore`, or to `.git/info/exclude`.

## Usage

Start from the project's checkout. The skill detects the forge, repository and reviewer from the `origin` remote.

| You say | What happens |
|---|---|
| `/toolkit-review-loop --labels cross-tenant` | Watches open PRs labeled `cross-tenant`, plus drafts that request your review. |
| `/toolkit-review-loop 12711 12713` | Reviews PRs 12711 and 12713 now, then keeps watching the saved labels. |
| `/toolkit-review-loop --labels a,b --agent claude --every 2m` | Watches two labels, reviews with the Solo `Claude` agent, and polls every 2 minutes. |
| "Re-review 12682 with Codex" | Starts a re-review of the current head. |
| "Report the PRs" | Lists every tracked PR with its status, labels, ticket and your last review. |

From a GitLab checkout the same commands work on MRs, for example in `eloquent-compatibility`: `/toolkit-review-loop 75`.

## The watcher

`scripts/watch-prs.sh` polls the forge and exits as soon as something happens, with one event per line. Run it in the background and start it again after each exit. Any agent or person can run it.

```bash
# GitHub or GitLab, detected from origin
~/.claude/skills/toolkit-review-loop/scripts/watch-prs.sh --labels jdm-compat-pre-install,cross-tenant

# Later runs reuse the saved labels
~/.claude/skills/toolkit-review-loop/scripts/watch-prs.sh --every 10m

# Another project than origin, or a self-hosted GitLab
~/.claude/skills/toolkit-review-loop/scripts/watch-prs.sh --forge gitlab --host gitlab.example.com --repo group/project
```

### Options

| Option | Default |
|---|---|
| `--labels a,b` | The value saved in `.labels`. |
| `--every 5m` | Poll window. Durations take `300`, `300s`, `5m` or `1h`. |
| `--settle 5m` | How old the newest commit must be before `CHANGED` fires. |
| `--hours 8` | Exit with `WATCH TIMEOUT` after this long with no events. |
| `--dir DIR` | Watcher state directory, `<project>/.context/reviews` by default |
| `--forge github\|gitlab` | `github.com` is GitHub, any other host is GitLab. |
| `--host HOST` | The `origin` host. |
| `--repo PATH` | The `origin` path. |
| `--reviewer LOGIN` | The logged-in `gh` or `glab` user. |

### Events

| Event | Meaning |
|---|---|
| `NEW <n>` | An open, ready PR with a watched label that is not in `.seen`. |
| `NEW <n> draft` | A draft PR that requests your review. |
| `CHANGED <n> <sha>` | A tracked PR has its own new commits after the last reviewed head. Merges of the default branch don't count. |
| `MERGED <n> <state>` | A tracked PR was merged or closed. |
| `REPORT <n> <file>` | A pending report exists and has not changed for 60 seconds. |
| `CIDONE <n> <sha> <file>` | Every CI job listed for the PR in `.awaitci` has finished. |
| `WATCH TIMEOUT` | No events for `--hours`. Run it again. |

### State files

State files live in the watcher state directory, one entry per line. New report paths are relative to the project root. The watcher also resolves legacy basenames relative to its state directory.

| File | Holds |
|---|---|
| `.labels` | Watched labels, comma-separated. |
| `.seen` | PR numbers being tracked. |
| `.closed` | Merged or closed PRs already handled. |
| `.drafts` | Draft PRs reviewed on request. |
| `.rereviewed` | `<n> <sha>`: the last reviewed head per PR. |
| `.pending` | `<report-file> <n>`: reports to wait for. |
| `.awaitci` | `<n> <sha> <report-file> <job>\|<job>`: approvals waiting on the PR's own test jobs. |

Example `.awaitci` line:

```text
12711 9a1fc2f0c1 .context/code-review/261210-0930_ASAVS-123_PR-12711_review-listings.md tests (Listings)|tests (Legacy Support)
```

## The posting rule

| Report holds | Verdict |
|---|---|
| A P1 at any likelihood | Request changes, with an inline comment per blocking finding. |
| A P2 with Likelihood High or Confirmed | Request changes. |
| Anything else | Approve once the PR's own tests pass in CI. |

- The review body holds only a brief overview, plus blocking findings that have no diff line.
- P3 and P4 findings, Medium and Low likelihood findings, and test gaps stay out of the body.
- A finding that another watched PR or a ticket already covers does not block.
- The rest of the CI suite does not gate approval: it has flaky tests. A failure the diff causes still does.
- Your own PRs get no posted review. Their findings go to you.

GitLab has no request-changes state over the API. There, blocking findings become unresolved diff threads, and the MR is not approved. `references/posting.md` has the commands for both forges.

## Files

| Path | Contents |
|---|---|
| `SKILL.md` | The orchestrator's instructions. |
| `references/briefs.md` | Brief templates: first review, re-review, GitLab MR. |
| `references/posting.md` | The posting rule and the GitHub and GitLab post commands. |
| `scripts/watch-prs.sh` | The watcher. |
