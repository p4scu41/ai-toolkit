# ai-toolkit

A collection of AI-powered tools, skills, agents, workflows, and configurations designed to enhance developer productivity and streamline software development.

Create a symlink to the resource:

```shell
ln -s ~/Documents/ai-toolkit/skills/* ~/.claude/skills/
ln -s ~/Documents/ai-toolkit/skills/* ~/.cursor/skills/
ln -s ~/Documents/ai-toolkit/skills/* ~/.codex/skills/
```

## Skill replay tests

Run from the repository root with Python 3.9+, an authenticated Codex CLI, Git, and PHP on `PATH`.

```sh
python3 -B evals/replay.py
python3 -B evals/replay.py --case qa-fresh --case qa-stale-head
```

Each replay uses a temporary workspace and synthetic service responses. Chained cases supply earlier evidence for the requested task, including snapshots with a changed revision, CI run, or thread state. The grader checks required and redundant service calls, report content, the Jira boilerplate, and the local PHP verification result. The suite runs the selected model through Codex and exits nonzero on a failed replay.

Inspect `summary.json` and each case's `trace.jsonl`, `report.md`, and `result.json` in the printed artifacts directory. Results include token usage and duration. Use `--model` to pin a model and `--jobs` to set concurrency. Supply a fresh `--output-dir` to keep the artifacts at a known path.
