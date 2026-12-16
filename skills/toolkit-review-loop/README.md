# toolkit-review-loop

Run code reviews on GitHub PRs and GitLab MRs through review agents in Solo, and post each verdict under your account by one fixed rule.

- One read-only `toolkit-code-review` agent per PR writes a report. Codex is the default agent.
- The orchestrating session reads the report, then approves or requests changes.
- A watcher script polls the forge and raises events for new, changed and merged PRs.
- It uses [Solo](https://soloterm.com/) to spawn subagents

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

Run the skill from a Git checkout or select one with `--dir`. With no options, it uses that checkout's `origin`, your authenticated forge account, and the Solo Codex agent. It checks immediately, then polls every five minutes for open, ready changes that request your review or match a saved label. If no labels are saved, new reviews start from direct review requests. It skips your own changes and watches tracked changes for updates and closures. The watcher waits five minutes after a new commit before re-reviewing it and restarts after eight quiet hours.

| You say | What happens |
|---|---|
| `/toolkit-review-loop` | Uses the defaults above and continues tracking existing reviews. |
| `/toolkit-review-loop 12711 12713` | Checks the named PRs immediately, then watches for events. Named numbers can bypass label and review-request matching. The open, draft, and self-review checks still apply. |
| `/toolkit-review-loop --authors alice,bob` | Adds open, ready changes by Alice or Bob, including ones with neither a watched label nor a review request. |
| `/toolkit-review-loop --labels cross-tenant,compat --authors alice,bob` | Watches PRs or MRs by Alice or Bob, changes with either label, and direct review requests. A change only needs to match one rule. |
| `/toolkit-review-loop --include-draft --labels cross-tenant --authors alice` | Includes Alice's drafts and ready changes, plus drafts and ready changes that match the label or request your review. |
| `/toolkit-review-loop --labels ""` | Clears saved labels. Direct review requests and existing tracked changes still drive the loop. |
| `/toolkit-review-loop --dir /work/backend --agent claude --every 2m` | Uses the backend checkout's origin and reviews with the Solo Claude agent. |
| `/toolkit-review-loop --repo https://github.com/example/backend --labels api --settle 10m --hours 2` | Watches the GitHub project, waits ten minutes for commits to settle, and re-arms the watcher after two quiet hours. |
| `/toolkit-review-loop 75 --repo https://gitlab.zgtools.net/group/subgroup/project --include-draft` | Checks MR !75 at the specified GitLab host, then watches the project with drafts enabled. |
| `/toolkit-review-loop --repo example/backend --dir .context/backend-reviews --every 30s` | Uses the current checkout's origin host with an explicit watcher state directory. |
| “Re-review 12682 with Codex” | Re-reviews the current head if the PR is eligible. |
| “Report the PRs” | Lists tracked changes and changes with watched labels, including status, ticket, labels, and your last review. |

Use forge usernames for `--authors`. A PR or MR that matches several discovery rules triggers one review. With `--include-draft`, the same rules also discover drafts. Explicitly named changes and tracked re-reviews still follow the open, draft, and self-review checks.

## The watcher

`scripts/watch-prs.sh` polls the forge and exits when it emits one or more events. The skill handles the events and starts it again. The watcher can also run on its own.

```bash
watch=skills/toolkit-review-loop/scripts/watch-prs.sh

# Infer the project and host from the checkout. Reuse saved labels.
bash "$watch"

# Print the watcher options and event formats.
bash "$watch" --help

# Include drafts and add Alice and Bob as sources alongside labels and review requests.
bash "$watch" --labels compat,api --authors alice,bob --include-draft --every 2m

# Select a checkout and watch a different project on the same host.
bash "$watch" --dir /work/backend --repo example/platform --settle 30s --hours 2

# Target a nested GitLab project on an explicit host.
bash "$watch" --repo https://gitlab.zgtools.net/group/subgroup/project --labels backend
```

### Options

| Option | Behavior |
|---|---|
| `--labels a,b` | Watch either label. Saves the list to `.labels`. Omit to reuse it, or pass an empty string to clear it. |
| `--authors alice,bob` | Also watch changes by these forge usernames. Drafts require `--include-draft`. |
| `--include-draft` | Include open drafts. Defaults to open, ready changes. |
| `--every 5m` | Poll interval. Also accepts `--interval`. Durations accept `300`, `300s`, `5m`, or `1h`. |
| `--settle 5m` | How old the newest commit must be before `CHANGED` fires. |
| `--hours 8` | Quiet hours before `WATCH TIMEOUT`. The skill re-arms after this event. |
| `--dir DIR` | A checkout root selects that checkout. A custom watcher state directory uses its enclosing checkout, or the current checkout if it is outside Git. State defaults to `<project>/.context/review-loop`. Use a separate custom state directory for each target repository. |
| `--repo URL\|PATH` | Defaults to the selected checkout's origin. A full repository URL supplies the host and path. A bare path uses the origin host. Default state for a different remote is scoped by its host and path. |
| `--help` | Show options and events. |

The skill handles explicit PR/MR numbers and `--agent NAME`. The watcher always discovers review requests for the authenticated account on the target host.

### Events

| Event | Meaning |
|---|---|
| `NEW <n>` | An eligible ready PR or MR with a watched label or author that is new to this loop. |
| `NEW <n> requested` | An eligible ready PR or MR that directly requests your review. |
| `NEW <n> draft` | An eligible draft with a watched label, watched author, or direct review request, when drafts are enabled. |
| `CHANGED <n> <sha>` | A tracked PR has its own new commits after the last reviewed head, excluding commits already on its target branch. |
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
| A P2 or P3 with Likelihood High or Confirmed | Request changes, with an inline comment per blocking finding when it can be anchored. |
| Anything else | Approve once the PR's own tests pass in CI. |

- The review body holds only a brief overview, plus blocking findings that have no diff line.
- Nonblocking findings and test gaps stay in the saved report.
- A finding that another watched PR or a ticket already covers does not block.
- The rest of the CI suite does not gate approval: it has flaky tests. A failure the diff causes still does.
- The loop skips your own PRs or MRs.

GitLab has no request-changes state over the API. There, blocking findings become unresolved diff threads, and the MR is not approved. `references/posting.md` has the commands for both forges.

## Files

| Path | Contents |
|---|---|
| `SKILL.md` | The orchestrator's instructions. |
| `references/briefs.md` | Brief templates: first review, re-review, GitLab MR. |
| `references/posting.md` | The posting rule and the GitHub and GitLab post commands. |
| `scripts/watch-prs.sh` | The watcher. |
