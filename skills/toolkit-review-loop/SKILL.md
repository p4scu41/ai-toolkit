---
name: toolkit-review-loop
description: Orchestrate GitHub PR and GitLab MR code reviews through read-only `toolkit-code-review` agents in Solo (Codex by default), keep every report in `.context/reviews/`, post the verdict yourself, and watch labels for new, changed and merged PRs.
when_to_use: Use whenever the user asks to review, re-review or watch PRs or MRs with Codex, Claude or other Solo agents, names labels to watch (such as `jdm-compat-pre-install` or `cross-tenant`), mentions eloquent-compatibility MRs, or asks you to post, approve or request changes on reviewed PRs, even if they don't name this skill.
argument-hint: "[PR/MR numbers] [--labels a,b] [--agent codex|claude] [--every 5m]"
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

Take each value from the user's request when given. Otherwise use the default.

| Input | Default |
|---|---|
| Project | The current working directory's git checkout (`git rev-parse --show-toplevel`). |
| Forge | From the `origin` remote: `github.com` is GitHub (`gh`), any other host is GitLab (`glab`). |
| Repository | The `origin` remote's path, for example `AryeoHQ/aryeo` or `vendor-platform/php-archetype/eloquent-compatibility`. |
| Reports and state | `<project>/.context/reviews/`. Check that `.context` is git-ignored. Never delete or overwrite a report. |
| Watched labels | A comma-separated list from the user, for example `jdm-compat-pre-install,cross-tenant`. The watcher saves it in `.labels`, so later runs reuse it. Draft PRs that explicitly request the user's review are always watched. |
| Poll window | `5m`. The user can give another, such as `2m` or `10m`: pass it as `--every`. |
| Reviewer login | The authenticated user: `gh api user --jq .login` or `glab api user \| jq -r .username`. Posts go out under it. |
| Review agent | `Codex`. If the user names another agent (for example `Claude`), use the Solo `list_agent_tools` entry with that name. |
| PR numbers | Any numbers in the request get a first review now, without waiting for the watcher. |

## 1. Start a review

1. Read the PR:
   - GitHub: `gh pr view <n> --json title,headRefName,headRefOid,isDraft,author,files`.
   - GitLab: `glab api projects/<project>/merge_requests/<n>` and `.../changes` for the files.
   The file list tells you which focus bullets to add.
2. Write the brief from `references/briefs.md`: first review, re-review, or GitLab MR. Keep its rules intact. They stop agents from posting, and from switching branches in the shared checkout, which would break the other agents.
3. Find the review agent's `agent_tool_id` with Solo `list_agent_tools` (the entry whose name matches the chosen agent). Call `spawn_agent` with that id and the brief, and name the agent `review-<n>`, or `review-<n>-r<k>` for a re-review. Start independent reviews in the same turn.
4. Record the state:
   - add `<n>` to `.seen`
   - add `<report> <n>` to `.pending`
   - add `<n> <head-sha>` to `.rereviewed`, so the watcher knows which head was reviewed and the same push doesn't trigger twice. GitLab has no review commit to fall back on, so never skip this there.

**Solo process limit.** Solo refuses a spawn past 20 processes ("License required for more than 20 processes"). Free slots by closing your own exited review agents whose reports are saved: merged PRs first, then reviews already posted. Read an agent's report before you close it, because closing deletes its pane. Never close agents you didn't start.

## 2. Watch for events

Run the watcher in the background from the project directory, and start it again every time it exits. It is plain bash with `git`, `jq` and `gh` or `glab`, so any agent or person can run it:

```bash
~/.claude/skills/toolkit-review-loop/scripts/watch-prs.sh --labels jdm-compat-pre-install,cross-tenant --every 5m
```

Pass `--labels` the first time, or when the user changes them. Later runs can omit it: the watcher reads `.labels`. It detects the forge, host, repository, reviewer, default branch and report folder itself. Override any of them with `--forge`, `--host`, `--repo`, `--reviewer` or `--dir`. `--help` lists every option.

It polls every `--every` and exits with one line per event. Handle every line, update the state files, then re-arm it.

| Event | What to do |
|---|---|
| `NEW <n>` | Start a first review (step 1). |
| `NEW <n> draft` | A draft PR, with or without the label, explicitly requests the user's review. Start a first review and add `<n>` to `.drafts`, so its new commits still raise CHANGED while it stays a draft. Post the result like any other PR. |
| `CHANGED <n> <sha>` | List the PR's own new commits (GitHub: `git log --no-merges <sha> --not <base> origin/<default-branch>`; GitLab: the MR's `commits` API). Close the PR's old agent and start a re-review. Name the commits in the brief. |
| `MERGED <n> <state>` | Close every `review-<n>*` agent and add `<n>` to `.closed`. Drop it from `.pending` and `.awaitci`. Post nothing. |
| `REPORT <n> <file>` | Read the report and apply the posting rule (step 3). Remove the line from `.pending`. |
| `CIDONE <n> <sha> <file>` | The PR's own test jobs finished at `<sha>`. Approve if they passed, or tell the user (step 3). |
| `WATCH TIMEOUT` | Re-arm. |

The watcher counts only the PR's own commits. When a branch takes the default branch, it brings dozens of commits that are already there, and those don't count. It also waits until the newest commit is `--settle` old (5 minutes), so a quick series of pushes usually gets one re-review. CIDONE waits only for the jobs named in the `.awaitci` line, the ones that hold the PR's own tests.

## 3. Post the result

Read `references/posting.md` before you post a review in a session. It has the GitHub and GitLab commands. In short:

- **Blocking findings:** a P1 at any likelihood, or a P2 with Likelihood High or Confirmed. Count new findings, plus earlier ones still not fixed or only partly fixed. Skip a finding that another related PR or a tracked ticket already covers: PRs with the watched labels are related.
- **If any finding blocks:** request changes. Each blocking finding goes inline on its diff line, and the body is a brief overview.
- **Otherwise:** approve with a brief overview, once the PR's own tests pass in CI.
- **Never in the body:** P3 or P4 findings, findings with Medium or Low likelihood, or test gaps.

When a report breaks the rule, follow the rule, not the agent. An agent's "Request changes" over a P3 still becomes an Approve.

**CI.** Don't wait for the whole suite: it has flaky tests. CI counts as green once the jobs running the PR's new or updated tests pass, and an unrelated failure needs no rerun. A failure the diff causes (for example a stale model annotation) still blocks. If the PR's own tests fail, don't approve: tell the user.

**Own PRs.** Skip posting on the user's own PRs: report the findings to the user instead.

## 4. Report to the user

After every change or submission, send a short report: reviews posted (with links), agents started or closed, events handled, and anything held back with its reason. Use a table when there are several PRs. End with one status line, for example "Waiting on PR events."

When the user asks to "report the PRs", list every tracked PR plus every PR with a watched label. Columns: number, status (open, draft, merged or closed, with the review decision), ticket from the title, labels, title, and the user's last review.

## Why it works this way

- **Agents post nothing; you post.** A review agent once posted notes and approved despite a read-only brief. Keeping posting in one place means every review on the user's account follows the rule. Still check the PR for stray posts before closing an agent.
- **The severity and likelihood rule.** The user chose "P1 at any likelihood, or P2 with High likelihood". Use that reading, not the literal "(P1 or P2) and High", which would approve a critical bug rated Medium.
- **Reports are kept.** The scratchpad once lost 11 reports, and the user wants them for later analysis, so they live in the project's `.context/reviews/`.
- **Exact line numbers and a Likelihood field.** Without them you can't place comments or apply the rule. Re-ask the agent rather than guess.
