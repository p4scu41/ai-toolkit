# ai-toolkit

A collection of agent skills for investigating software issues, creating Jira tickets, implementing changes, planning manual QA, reviewing code, and resolving PR or MR feedback. Run a skill on its own or reuse its verified results in the next skill.

## Install the skills

From this repository's root, set `skills_dir` to the personal skills directory for your client.

| Client | Personal skills directory | Invoke a skill |
| --- | --- | --- |
| Codex | `~/.agents/skills/` | Select it from the skill picker or mention it by name, such as `$toolkit-investigation`. [Codex skills guide](https://learn.chatgpt.com/docs/build-skills) |
| Claude Code | `~/.claude/skills/` | Use the skill's slash command, such as `/toolkit-investigation`. [Claude Code skills guide](https://code.claude.com/docs/en/skills) |
| Cursor | `~/.cursor/skills/` | Ask Agent to use `toolkit-investigation` or select it from the `/` menu when available. [Cursor skill locations](https://forum.cursor.com/t/cursor-doesnt-know-new-skills-arens-saved/158507/5) · [Cursor IDE release notes](https://prod.cursor.com/docs/release-notes/ide) |

```sh
source_dir="$HOME/Documents/ai-toolkit/skills"

for dir in "$HOME/.agents/skills" "$HOME/.claude/skills"; do
  [ -d "$dir" ] || continue

  for skill in investigation create-ticket implement testing-plan code-review resolve-comments review-loop; do
    target="$source_dir/toolkit-$skill"
    link="$dir/toolkit-$skill"
    [ -f "$target/SKILL.md" ] || continue

    if [ -L "$link" ]; then
      [ "$link" -ef "$target" ] || ln -sfn "$target" "$link"
    elif [ ! -e "$link" ]; then
      ln -s "$target" "$link"
    fi
  done
done
```

### Uninstall

```shell
for dir in "$HOME/.agents/skills" "$HOME/.claude/skills"; do
  [ -d "$dir" ] || continue

  for skill in investigation create-ticket implement testing-plan code-review resolve-comments review-loop; do
    link="$dir/toolkit-$skill"
    if [ -L "$link" ]; then
      rm -- "$link"
    fi
  done
done
```

### Claude Code status line

The Claude Code settings use `~/.claude/statusline.sh`. Install `.claude/statusline-transcript.py` beside the shell script to enable incremental JSONL metrics with Python 3. The shell script uses its bundled `jq` parsing when the helper or Python is unavailable. The helper stores transcript offsets and counts under `${XDG_CACHE_HOME:-$HOME/.cache}/ai-toolkit/statusline`.

## Use each skill

### `toolkit-investigation`

Diagnoses bugs and incidents from code, telemetry, and other evidence. The read-only report covers cause and confidence, impact, and next steps.

- **Standalone** — “Use `toolkit-investigation` to diagnose ASAVS-123. Here are the staging logs and time window.”
- **Chained** — Use the investigation report to file a Jira ticket, implement a fix, or build a manual QA plan for the proposed fix.

### `toolkit-create-ticket`

Creates an issue in the `ASAVS` Jira project with evidence, expected behavior, and acceptance criteria. Returns the confirmed issue link.

- **Standalone** — “Use `toolkit-create-ticket` to file an ASAVS bug from this report. Include the observed behavior, expected behavior, and evidence.”
- **Chained** — “Use `toolkit-create-ticket` to file a bug from the investigation above.” Use the confirmed issue and its criteria as input to `toolkit-implement`.

### `toolkit-implement`

Implements a feature or fix from a request, plan, investigation, or Jira issue. Reports the change, verification evidence, and delivery status.

- **Standalone** — “Use `toolkit-implement` to fix ASAVS-123 in guided mode. Keep the work local.”
- **Chained** — “Use `toolkit-implement` to fix the issue we just filed. Open a draft PR after validation.” Use the resulting change and validation notes for QA or code review.

**Autonomous** mode is the default and includes committing, pushing, and opening a draft PR or MR. **Guided** mode waits for approval of the plan before editing. **Plan Only** returns an implementation plan. State restrictions such as `keep the work local` or `leave edits uncommitted` in your request.

### `toolkit-testing-plan`

Writes a manual QA plan with shared setup, test cases, expected outcomes, and regression checks.

- **Standalone** — “Use `toolkit-testing-plan` to write a manual QA plan for PR #42. Cover permissions, setup, and regressions.” Include the repository or PR link when the number alone is ambiguous.
- **Chained** — “Use `toolkit-testing-plan` to build a QA plan from the implementation above.” For a proposed fix, pass the investigation findings and specify that implementation is pending.

### `toolkit-code-review`

Independently reviews a Laravel change and reports actionable findings with severity, code locations, and CI status when available.

- **Standalone** — “Use `toolkit-code-review` to review this PR for correctness, authorization, and regressions.” Supply a PR or MR link, commit, branch, or diff. You can also ask it to review local changes.
- **Chained** — “Use `toolkit-code-review` to review the full change just implemented.” For follow-up on existing PR or MR threads, invoke `toolkit-resolve-comments` with the review and thread context.

### `toolkit-resolve-comments`

Evaluates existing GitHub PR or GitLab MR feedback. Produces one entry per thread, including individual comments, decisions, replies, and resolutions.

- **Standalone** — “Use `toolkit-resolve-comments` to triage the open threads on PR #42 and propose replies. Triage only.” Supply the PR or MR link if needed to identify the target.
- **Chained** — “Use `toolkit-resolve-comments` to triage the existing threads on the PR we just reviewed. Reuse the diff and refresh changed threads.” Explicitly authorize any edits, commits, pushes, replies, or thread resolution you want performed.

### `toolkit-review-loop`

Coordinates reviews and re-reviews with Solo and reports progress across PRs or MRs. It delegates individual reviews to `toolkit-code-review`. It uses [Solo](https://soloterm.com/) to spawn subagents. [Review loop guide](skills/toolkit-review-loop/README.md)

- **Standalone** — “Use `toolkit-review-loop` to review PR #42.” Add labels when you want the loop to watch related changes.
- **Chained** — Use the individual code-review reports as evidence for a follow-up review or for triaging existing threads.

## Saved reports

Each skill saves Markdown under `.context/<skill-name-without-toolkit-prefix>/` in the current project's Git root, or the workspace root for a non-Git project. The filename uses `YYMMDD-HHMM_[TICKET-ID]_[PR-N or MR-N]_short-title.md` and the local date and time. Missing identifiers and their separators are omitted. The title is lowercase and hyphenated. If a name already exists, the skill adds a numeric suffix to the title.

```text
.context/code-review/261210-0930_ASAVS-123_PR-42_reservation-approval.md
.context/testing-plan/261210-0945_MR-75_checkout-regressions.md
.context/investigation/261210-1010_approval-timeout.md
```

The chat response links to the file. Use that link as input to a later skill along with any scope or revision updates. Review-loop summaries go in `.context/review-loop/` and the individual reviews it delegates go in `.context/code-review/`.

## Chain skills in one conversation

Invoke each next skill in the same conversation and point it to the earlier result. Carry forward the evidence, Jira issue and criteria, or PR/MR identity, base, head, and diff as relevant. The next skill reuses context that still matches the target and refreshes missing or stale information, such as a new diff, rerun CI, or updated review threads. If you switch conversations, attach the report or provide the relevant excerpts and source links.

Each arrow shows a handoff you can request. Review findings can guide comment triage, which also needs the actual PR or MR threads.

```mermaid
flowchart LR
    investigation["toolkit-investigation"]
    ticket["toolkit-create-ticket"]
    implementation["toolkit-implement"]
    qa["toolkit-testing-plan"]
    review["toolkit-code-review"]
    resolution["toolkit-resolve-comments"]
    loop["toolkit-review-loop"]

    investigation -->|Findings and evidence| ticket
    investigation -->|Cause and proposed fix| implementation
    investigation -->|Symptoms and expected behavior| qa
    ticket -->|Jira issue and acceptance criteria| implementation
    implementation -->|Change and validation results| qa
    implementation -->|Base, head, and diff| review
    review -->|Review context and existing threads| resolution
    loop -->|Review brief| review
    review -->|Saved review report| loop
```

## Skill replay tests

Run from the repository root with Python 3.9+, an authenticated Codex CLI, Git, PHP, Bash, and `jq` on `PATH`. Watcher-only replays use Python, Git, Bash, and `jq`.

```sh
python3 -B evals/replay.py
python3 -B evals/replay.py --case qa-fresh --case qa-stale-head
python3 -B evals/replay.py --case watcher-github-overlap --case watcher-gitlab-drafts
python3 -B evals/replay.py --case posting-github-p3-high --case posting-gitlab-p3-medium
python3 -B evals/replay.py --case posting-github-stale-head-blocking --case posting-gitlab-ci-pending
python3 -B evals/replay.py --case watcher-github-ci-all-required --case watcher-gitlab-duplicate-filters
python3 -B evals/replay.py --case posting-github-stale-base-approval --case posting-gitlab-stale-base-blocking
```

Each replay uses a temporary workspace and synthetic service responses. Chained cases supply earlier evidence for the requested task, including snapshots with a changed revision, CI run, or thread state. The skill grader checks required and redundant service calls, report content and paths, Jira issue content, and the local PHP verification result. The watcher cases run the Bash script against local GitHub and GitLab CLI fixtures and check author-only discovery, overlapping rules, draft opt-in, duplicate filters, and CI completion when jobs appear across multiple polls. The suite exits nonzero on a failed replay.

Posting cases replay completed worker reports with one P3 finding and passing CI. They verify that High and Confirmed produce a GitHub request for changes or a GitLab diff discussion and no approval. Medium and Low produce an approval without posting the finding. The grader reads the calls made to the fixture integration, including the diff anchors for inline findings.

On both forges, the posting cases also verify that a new head or effective diff base invalidates both approval and change-request verdicts. Pending or failed required jobs hold approval. A CI completion event allows approval once every required job passes at the reviewed head, even if an unrelated job failed. The grader also verifies the exact review footer and the head pinned by the approval.

Inspect `summary.json` and each case's `trace.jsonl` and `result.json` in the printed artifacts directory. Skill cases also capture chat, token usage, and the saved report. Watcher cases capture the emitted events in `events.txt`. Use `--model` to pin the model for skill cases and `--jobs` to set concurrency. Supply a fresh `--output-dir` to keep the artifacts at a known path.
