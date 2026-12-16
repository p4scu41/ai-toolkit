---
name: toolkit-review-loop
description: Orchestrate GitHub PR and GitLab MR reviews in Solo, post authorized verdicts, and watch for new, changed, and merged PRs or MRs.
when_to_use: Use whenever the user asks to review, re-review or watch PRs or MRs with Codex, Claude or other Solo agents, names labels to watch (such as `jdm-compat-pre-install` or `cross-tenant`), mentions eloquent-compatibility MRs, or asks you to post, approve or request changes on reviewed PRs, even if they don't name this skill.
argument-hint: "[PR/MR numbers] [--repo URL|PATH] [--dir DIR] [--labels a,b] [--authors alice,bob] [--include-draft] [--agent codex|claude] [--every 5m]"
allowed-tools:
  - Bash(gh:*)
  - Bash(glab:*)
  - Bash(git:*)
  - Bash(jq:*)
  - Bash(~/.claude/skills/toolkit-review-loop/scripts/watch-prs.sh:*)
  - Read
  - Write
  - Edit
  - mcp__solo__list_agent_tools
  - mcp__solo__spawn_agent
  - mcp__solo__list_processes
  - mcp__solo__close_proce
---

# Review loop

You orchestrate. Review agents in Solo do the reviewing, each writing one report file. You decide what to post, post it, and keep the user informed. `README.md` in this folder explains the loop for people; this file is what you follow.

## Inputs

Use the requested options and keep them on every watcher restart. See the [usage guide](README.md#usage) for examples.

| Input | Default and behavior |
|---|---|
| `--dir DIR` | The current Git checkout. A checkout root selects that project. A custom state directory uses its enclosing checkout, or the current checkout if it is outside Git. |
| `--repo URL\|PATH` | The selected checkout's `origin`. A project URL supplies the host and full path, including GitLab subgroups. A bare path uses the origin host. Use GitHub for `github.com` and GitLab for other hosts. Use that same repository and host for all metadata, agent briefs, CI and posting. |
| Reports and state | Individual reports go in `<project>/.context/code-review/` and loop summaries in `<project>/.context/review-loop/`. Watcher state goes in the requested state directory or `<project>/.context/review-loop/`, beside the loop summaries. For a different remote project, the default state path has an additional URL-encoded `host/project-path` directory. Use only earlier reports verified to belong to the same remote project. Check that `.context` is git-ignored. |
| `--labels a,b` | Reuse the state directory's saved `.labels`. Labels add discovery alongside review requests and watched authors. Use `--labels ""` to clear saved labels. |
| `--authors alice,bob` | Also discover open changes by these forge usernames, even without a matching label or review request. Applies the same draft and self-review rules. |
| `--include-draft` | Include open drafts that meet the same selection rules as ready PRs or MRs. With the flag omitted, review only open, ready changes. |
| `--every`, `--settle`, `--hours` | Poll every `5m`, wait for new commits to settle for `5m`, and restart the watcher after `8` hours without events. |
| `--agent NAME` | Codex. Match another agent by name in Solo `list_agent_tools`. |
| PR/MR numbers | Process eligible numbers immediately even without a label or review request, then watch for events. |

Resolve identity on the target host with `gh api --hostname github.com user --jq .login` or `glab api --hostname <host> user | jq -r .username`. Use that authenticated identity for review requests, self-review checks, and posting.

## 1. Start a review

1. Read current metadata from the selected repository and check eligibility before requesting the file list or spawning an agent. Report why an explicitly named change was skipped.
   - GitHub: `gh pr view <n> -R <host/owner/repo> --json title,state,headRefName,headRefOid,baseRefName,baseRefOid,isDraft,author`. Read `files` for an eligible PR.
   - GitLab: `glab api --hostname <host> projects/<encoded-project>/merge_requests/<n>`. Check `state`, `draft` or `work_in_progress`, and `author.username`. Read `.../changes` for an eligible MR.
   Use the file list to pick focus bullets.
2. Choose the report path in `.context/code-review/` using the naming rules below before starting each agent. Insert its absolute path into the applicable brief from `references/briefs.md`. Consult earlier reports for the same PR or MR number when preparing a re-review, including legacy reports already saved in the watcher state directory.
   Include the verified evidence already in context using the handoff in that reference. Pass links or paths for large artifacts and let the worker retrieve missing evidence once.
3. Find the review agent's `agent_tool_id` with Solo `list_agent_tools` (the entry whose name matches the chosen agent). Call `spawn_agent` with that id and the brief, and name the agent `review-<n>`, or `review-<n>-r<k>` for a re-review. Start independent reviews in the same turn.
4. Before recording state for a default-directory run, let the watcher import any legacy state. If dispatching explicit numbers before the first poll and only the legacy state exists, initialize with `--hours 0` and the same repository and directory options. Then record the state:
   - add `<n>` to `.seen`
   - add `<report> <n>` to `.pending`, where `<report>` is the project-relative `.context/code-review/...md` path. Use the same path when recording `.awaitci`.
   - add `<n> <head-sha>` to `.rereviewed`, so the watcher knows which head was reviewed and the same push doesn't trigger twice. GitLab has no review commit to fall back on, so never skip this there.

**Solo process limit.** Solo refuses a spawn past 20 processes ("License required for more than 20 processes"). Free slots by closing your own exited review agents whose reports are saved: merged PRs first, then reviews already posted. Read an agent's report before you close it, because closing deletes its pane. Never close agents you didn't start.

## 2. Watch for events

Run the watcher in the background from the project directory, and start it again every time it exits. It is plain bash with `git`, `jq` and `gh` or `glab`, so any agent or person can run it:

```bash
~/.claude/skills/toolkit-review-loop/scripts/watch-prs.sh --labels jdm-compat-pre-install,cross-tenant --every 5m
```

The first poll runs immediately. It discovers eligible open changes with a watched label, a direct review request for the authenticated user, or a watched author. Each can emit one `NEW` even when it matches several rules. On GitHub, if the authenticated user already submitted a review on a review-requested PR, the watcher tracks that review's SHA as the baseline for `CHANGED`.

The watcher exits with one line per event. Handle each line, update the state files, then re-arm it. Pass the same repository, directory, draft, author and timing options each time. The watcher reads saved labels when `--labels` is omitted. `--help` lists the watcher options.

| Event | What to do |
|---|---|
| `NEW <n> [requested\|draft]` | Start a first review (step 1). The optional suffix identifies a direct review request or a draft enabled by `--include-draft`. |
| `CHANGED <n> <sha>` | List the change's own new commits. For GitHub, exclude the last reviewed SHA and the PR's actual target SHA, or use the PR commits API. For GitLab, use the MR commits API. Close the old agent and start a re-review. Name the commits in the brief. |
| `MERGED <n> <state>` | Close every `review-<n>*` agent and add `<n>` to `.closed`. Drop it from `.pending` and `.awaitci`. Post nothing. |
| `REPORT <n> <file>` | Read the report and apply the posting rule (step 3). Resolve `.context/...` paths from the project root and legacy basenames from the watcher state directory. Remove the line from `.pending`. |
| `CIDONE <n> <sha> <file>` | The PR's own test jobs finished at `<sha>`. Approve if they passed, or tell the user (step 3). |
| `WATCH TIMEOUT` | Re-arm. |

The watcher excludes commits already reachable from the change's target branch. It also waits until the newest commit is `--settle` old (5 minutes), so a quick series of pushes usually gets one re-review. CIDONE waits only for the jobs named in the `.awaitci` line, the ones that hold the PR's own tests.

## 3. Post the result

Read `references/posting.md` before you post a review in a session. It has the GitHub and GitLab commands. In short:

Recheck that the reviewed head is current and the change is still eligible before posting, including on `CIDONE`. If it became ineligible, keep the saved report and tell the user why posting was held.

- **Blocking findings:** P1 at any likelihood, or P2 or P3 with Likelihood High or Confirmed. Include new findings and earlier ones still unfixed or only partly fixed. Apply the related PR or ticket exception in [the posting rule](references/posting.md#the-rule).
- **If any finding blocks:** request changes. Place each blocking finding inline when it has a diff anchor. Put the brief overview and any unanchored blocking findings in the body.
- **Otherwise:** approve with a brief overview, once the change's own tests pass in CI. Keep nonblocking findings and test gaps in the saved report.

**CI.** Don't wait for the whole suite: it has flaky tests. CI counts as green once the jobs running the PR's new or updated tests pass, and an unrelated failure needs no rerun. A failure the diff causes (for example a stale model annotation) still blocks. If the PR's own tests fail, don't approve: tell the user.

**Own PRs.** Exclude the authenticated user's own changes before starting a worker or posting. Mention explicitly requested changes that were skipped.

**Footer:** Include this message at the bottom on the review body:

```markdown
_AI-automated review. Findings are suggestions and require human validation before being treated as blockers._
```

## 4. Report to the user

After every change or submission, send a short report: reviews posted (with links), agents started or closed, events handled, and anything held back with its reason. Use a table when there are several PRs. End with one status line, for example "Waiting on PR events."

When the user asks to "report the PRs", list every tracked PR plus every PR with a watched label. Columns: number, status (open, draft, merged or closed, with the review decision), ticket from the title, labels, title, and the user's last review.

## Save the report

Save each user-facing status report as a new Markdown file in the current project's `.context/review-loop/`. Create the directory if needed. Use `YYMMDD-HHMM_[TICKET-ID]_[PR-N or MR-N]_short-title.md` with the current local date and time. Use the same naming rule for worker reports in `.context/code-review/`, using dispatch time for their reserved filenames. Omit unknown or non-unique identifiers and their separators. Use a short lowercase hyphenated title. If a path already exists or is reserved in `.pending`, append `-2`, `-3`, and so on to the title. Confirm the saved file exists and link it in chat. If writing is blocked, deliver the report in chat and report the blocker. Keep local report links and files out of commits and posts to the forge.

## Why it works this way

- **Agents post nothing; you post.** A review agent once posted notes and approved despite a read-only brief. Keeping posting in one place means every review on the user's account follows the rule. Still check the PR for stray posts before closing an agent.
- **Reports are kept.** The project retains the individual code reviews and the loop's status reports for later analysis.
- **Exact line numbers and a Likelihood field.** Without them you can't place comments or apply the rule. Re-ask the agent rather than guess.
