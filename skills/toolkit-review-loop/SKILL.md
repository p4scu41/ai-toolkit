---
name: codex-review-loop
description: Orchestrate PR and MR code reviews through Codex agents in Solo. Start one read-only `toolkit-code-review` agent per PR, keep every report in `.context/reviews/`, and post the result yourself, with Request changes and inline comments only for P1 findings or P2 findings with High likelihood, otherwise Approve once CI is green. Also watch a label for new PRs, re-review PRs that get new commits, and close agents when PRs merge. Use this whenever the user asks to review, re-review or watch PRs or MRs with Codex or Solo subagents, mentions the `jdm-compat-pre-install` label, eloquent-compatibility MRs, or asks you to post, approve or request changes on reviewed PRs, even if they don't name this skill.
---

# Codex review loop

You orchestrate. Codex agents in Solo do the reviewing, each writing one report file. You decide what to post, post it, and keep the user informed.

## Defaults

| Setting | Value |
|---|---|
| Reports and state | `~/Documents/aryeo/.context/reviews/` (git-ignored). Never delete or overwrite a report. |
| Repository | `AryeoHQ/aryeo`, checkout `~/Documents/aryeo` |
| Watched labels | `jdm-compat-pre-install` and `cross-tenant` (comma-separated in the watch command), plus draft PRs that explicitly request the user's review |
| Reviewer login | `p4scu41`, the user's GitHub account. Posts go out under it. |
| Agent runtime | Solo `list_agent_tools` → the `Codex` entry (`codex --approve-for-me`) |
| Package MRs | GitLab `vendor-platform/php-archetype/eloquent-compatibility`, via `glab` |

If the user names a different repo, label or folder, use theirs.

## 1. Start a review

1. Read the PR: `gh pr view <n> --json title,headRefName,isDraft,author,files`. The file list tells you which focus bullets to add.
2. Write the brief from `references/briefs.md`: first review, re-review, or GitLab MR. Keep its rules intact. They stop agents from posting, and from switching branches in the shared checkout, which would break the other agents.
3. Call `spawn_agent` with the brief and name the agent `review-<n>`, or `review-<n>-r<k>` for a re-review. Start independent reviews in the same turn.
4. Record the state:
   - add `<n>` to `.seen`
   - add `<report> <n>` to `.pending`
   - for a re-review, add `<n> <head-sha>` to `.rereviewed`, so the same push doesn't trigger twice

**Solo process limit.** Solo refuses a spawn past 20 processes ("License required for more than 20 processes"). Free slots by closing your own exited review agents whose reports are saved: merged PRs first, then reviews already posted. Read an agent's report before you close it, because closing deletes its pane. Never close agents you didn't start.

## 2. Watch for events

Run the watcher in the background, and start it again every time it exits:

```bash
~/.claude/skills/codex-review-loop/scripts/watch-prs.sh \
  ~/Documents/aryeo/.context/reviews AryeoHQ/aryeo jdm-compat-pre-install,cross-tenant p4scu41 ~/Documents/aryeo
```

It polls every 5 minutes and exits with one line per event. Handle every line, update the state files, then re-arm it.

| Event | What to do |
|---|---|
| `NEW <n>` | Start a first review (step 1). |
| `NEW <n> draft` | A draft PR, with or without the label, explicitly requests the user's review. Start a first review and add `<n>` to `.drafts`, so its new commits still raise CHANGED while it stays a draft. Post the result like any other PR. |
| `CHANGED <n> <sha>` | List the PR's own commits: `git log --no-merges <sha> --not <base> origin/main`. Close the PR's old agent and start a re-review. Name the commits in the brief. |
| `MERGED <n> <state>` | Close every `review-<n>*` agent and add `<n>` to `.closed`. Drop it from `.pending` and `.awaitci`. Post nothing. |
| `REPORT <n> <file>` | Read the report and apply the posting rule (step 3). Remove the line from `.pending`. |
| `CIDONE <n> <sha> <file>` | The PR's own test jobs finished at `<sha>`. Approve if they passed, or tell the user (step 3). |
| `WATCH TIMEOUT` | Re-arm. |

The watcher counts only the PR's own commits. When a branch takes main, it brings dozens of commits that are already on main, and those don't count. It also waits until the newest commit is 5 minutes old, so a quick series of pushes usually gets one re-review. CIDONE waits only for the check runs named in the `.awaitci` line, the jobs that hold the PR's own tests.

## 3. Post the result

Read `references/posting.md` before you post a review in a session. In short:

- **Blocking findings:** a P1 at any likelihood, or a P2 with Likelihood High or Confirmed. Count new findings, plus earlier ones still not fixed or only partly fixed. Skip a finding that another related PR or a tracked ticket already covers: the labeled PRs are related.
- **If any finding blocks:** submit `REQUEST_CHANGES`. Each blocking finding goes inline on its diff line, and the body is a brief overview.
- **Otherwise:** submit `APPROVE` with a brief overview, once the PR's own tests pass in CI.
- **Never in the body:** P3 or P4 findings, findings with Medium or Low likelihood, or test gaps.

When a report breaks the rule, follow the rule, not the agent. An agent's "Request changes" over a P3 still becomes an Approve.

**CI.** Don't wait for the whole suite: it has flaky tests. CI counts as green once the jobs running the PR's new or updated tests pass, and an unrelated failure (for example a query-plan test on another table) needs no rerun. If the PR's own tests fail, don't approve: tell the user.

## 4. Report to the user

After every change or submission, send a short report: reviews posted (with links), agents started or closed, events handled, and anything held back with its reason. Use a table when there are several PRs. End with one status line, for example "Waiting on PR events."

When the user asks to "report the PRs", list every tracked PR plus every PR with the label. Columns: number, status (open, draft, merged or closed, with GitHub's review decision), ticket from the title, labels, title, and the user's last review.

## Why it works this way

- **Agents post nothing; you post.** A Codex agent once posted notes and approved despite a read-only brief. Keeping posting in one place means every review on the user's account follows the rule. Still check GitHub or GitLab for stray posts before closing an agent.
- **The severity and likelihood rule.** The user chose "P1 at any likelihood, or P2 with High likelihood". Use that reading, not the literal "(P1 or P2) and High", which would approve a critical bug rated Medium.
- **Reports are kept.** The scratchpad once lost 11 reports, and the user wants them for later analysis, so they live in `.context/`.
- **Exact line numbers and a Likelihood field.** Without them you can't place comments or apply the rule. Re-ask the agent rather than guess.
