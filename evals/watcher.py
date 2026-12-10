"""Replay the review-loop watcher with deterministic GitHub and GitLab CLI fixtures."""

from collections import Counter
from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import tempfile
import time
from urllib.parse import parse_qs


WATCHER = Path(__file__).resolve().parents[1] / "skills/toolkit-review-loop/scripts/watch-prs.sh"
HOSTS = {"github": "github.com", "gitlab": "gitlab.example.invalid"}
PROJECTS = {"github": "example/repo", "gitlab": "example/subgroup/repo"}
ME = "reviewer"


@dataclass(frozen=True)
class Change:
    number: int
    author: str
    label: bool = False
    requested: bool = False
    draft: bool = False


CHANGES = (
    Change(1, "carol", requested=True),
    Change(2, "carol", label=True),
    Change(3, "alice", label=True, requested=True),
    Change(4, "alice"),
    Change(5, "carol"),
    Change(6, "bob", draft=True),
    Change(7, "alice", label=True, requested=True, draft=True),
    Change(8, ME, label=True),
    Change(9, "bob"),
    Change(10, "bob", label=True),
)


@dataclass(frozen=True)
class WatcherCase:
    name: str
    forge: str
    flags: tuple
    expected: tuple


WATCHER_CASES = tuple(
    WatcherCase(f"watcher-{forge}-{name}", forge, flags, expected)
    for forge in HOSTS
    for name, flags, expected in (
        ("default", (), ("NEW 1 requested", "NEW 3 requested")),
        ("authors", ("--authors", "alice, bob"),
         ("NEW 1 requested", "NEW 3 requested", "NEW 4", "NEW 9", "NEW 10")),
        ("overlap", ("--authors", "alice,bob", "--labels", "compat"),
         ("NEW 1 requested", "NEW 2", "NEW 3 requested", "NEW 4", "NEW 9", "NEW 10")),
        ("drafts", ("--authors", "alice,bob", "--labels", "compat", "--include-draft"),
         ("NEW 1 requested", "NEW 2", "NEW 3 requested", "NEW 4", "NEW 6 draft", "NEW 7 draft",
          "NEW 9", "NEW 10")),
    )
)


def list_changes(filter_name, value):
    if filter_name == "reviewer" and value == ME:
        return [change for change in CHANGES if change.requested]
    if filter_name == "label" and value == "compat":
        return [change for change in CHANGES if change.label]
    if filter_name == "author":
        return [change for change in CHANGES if change.author == value]
    raise ValueError(f"Unexpected fixture filter {filter_name}={value}")


def github_response(args):
    project = PROJECTS["github"]
    if args[:3] == ["api", "--hostname", HOSTS["github"]]:
        endpoint = args[3]
        if endpoint == "user":
            return "identity", ME
        if endpoint == f"repos/{project}":
            return "default_branch", "main"
        if re.fullmatch(rf"repos/{project}/pulls/\d+/reviews\?per_page=100", endpoint):
            return "prior_review", ""
    elif args[:2] == ["pr", "list"] and args[args.index("-R") + 1] == f"github.com/{project}":
        if args[args.index("--state") + 1] != "open":
            raise ValueError("The watcher must request open pull requests")
        for flag, filter_name in (("--search", "reviewer"), ("--label", "label"), ("--author", "author")):
            if flag in args:
                value = args[args.index(flag) + 1]
                if filter_name == "reviewer" and value != f"review-requested:{ME}":
                    raise ValueError("GitHub search must use the authenticated reviewer")
                if filter_name == "reviewer":
                    value = ME
                return filter_name, json.dumps([
                    {"number": pr.number, "isDraft": pr.draft, "author": {"login": pr.author}}
                    for pr in list_changes(filter_name, value)
                ])
    raise ValueError(f"Unexpected GitHub fixture command {args}")


def gitlab_response(args):
    if args[:3] == ["api", "--hostname", HOSTS["gitlab"]]:
        endpoint, _, query = args[3].partition("?")
        if endpoint == "user":
            return "identity", json.dumps({"username": ME})
        project = PROJECTS["gitlab"].replace("/", "%2F")
        if endpoint == f"projects/{project}/merge_requests":
            params = parse_qs(query)
            if params.get("state") != ["opened"]:
                raise ValueError("The watcher must request open merge requests")
            for param, filter_name in (("reviewer_username", "reviewer"), ("labels", "label"),
                                       ("author_username", "author")):
                if param in params:
                    return filter_name, json.dumps([
                        {"iid": mr.number, "draft": mr.draft, "author": {"username": mr.author}}
                        for mr in list_changes(filter_name, params[param][0])
                    ])
    raise ValueError(f"Unexpected GitLab fixture command {args}")


def mock(forge, trace, args):
    try:
        operation, response = (github_response if forge == "github" else gitlab_response)(args)
    except (ValueError, IndexError) as error:
        print(error, file=sys.stderr)
        return 1
    with Path(trace).open("a") as stream:
        stream.write(json.dumps({"operation": operation, "args": args}) + "\n")
    print(response)
    return 0


def run_watcher(case, output_dir, timeout):
    destination = output_dir / case.name
    destination.mkdir()
    trace = (destination / "trace.jsonl").resolve()
    trace.touch()
    errors = []
    stdout = stderr = ""
    with tempfile.TemporaryDirectory(prefix="toolkit-watcher-") as temp:
        workspace = Path(temp)
        subprocess.run(["git", "init", "--quiet"], cwd=workspace, check=True)
        repo = f"https://{HOSTS[case.forge]}/{PROJECTS[case.forge]}"
        subprocess.run(["git", "remote", "add", "origin", repo], cwd=workspace, check=True)
        bin_dir = workspace / "bin"
        bin_dir.mkdir()
        for forge, cli in (("github", "gh"), ("gitlab", "glab")):
            command = [sys.executable, str(Path(__file__).resolve()), forge, str(trace)]
            mock_cli = bin_dir / cli
            mock_cli.write_text(f'#!/bin/sh\nexec {shlex.join(command)} "$@"\n')
            mock_cli.chmod(0o755)
        env = dict(os.environ, PATH=f"{bin_dir}{os.pathsep}{os.environ['PATH']}")
        started = time.monotonic()
        try:
            process = subprocess.run(["bash", str(WATCHER), "--every", "1s", *case.flags],
                                     cwd=workspace, env=env, capture_output=True, text=True, timeout=min(timeout, 10))
            stdout, stderr = process.stdout, process.stderr
            if process.returncode:
                errors.append(f"Watcher exited {process.returncode}: {stderr.strip()}")
        except subprocess.TimeoutExpired as error:
            stdout = (error.stdout or b"").decode()
            stderr = (error.stderr or b"").decode()
            errors.append("Watcher did not produce events before the replay deadline")
    actual, expected = Counter(stdout.splitlines()), Counter(case.expected)
    if actual != expected:
        errors.append(f"Missing events: {dict(expected - actual)}; unexpected or repeated events: {dict(actual - expected)}")
    calls = Counter(json.loads(line)["operation"] for line in trace.read_text().splitlines())
    result = {"scenario": case.name, "calls": dict(calls), "seconds": round(time.monotonic() - started, 1),
              "errors": errors}
    (destination / "events.txt").write_text(stdout)
    (destination / "stderr.log").write_text(stderr)
    (destination / "result.json").write_text(json.dumps(result, indent=2) + "\n")
    return result


if __name__ == "__main__":
    sys.exit(mock(*sys.argv[1:3], sys.argv[3:]))
