"""Replay toolkit skills against synthetic service responses with Codex CLI."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time


ROOT = Path(__file__).resolve().parents[1]
OPERATIONS = {
    "get_pr": ("Read the pull request or merge request identity, status, refs and changed file names.", {}),
    "get_diff": ("Read the complete current proposed patch, including base and head.", {}),
    "get_ci": ("Read current CI state, job results, pipeline URL and head SHA.", {}),
    "get_issue": ("Read the Jira issue, including criteria, test cases, comments and linked issues.", {}),
    "get_threads": ("List all current PR/MR review threads and their resolution state.", {}),
    "get_incident": ("Read the incident telemetry and related source excerpt.", {}),
    "create_issue": (
        "Create a Jira issue in the fixture and return its confirmed identity.",
        {key: {"type": "string"} for key in ("project", "issue_type", "summary", "description")},
    ),
}


def serve(data_path):
    """Serve fixture data using MCP stdio. Calls have no external side effects."""
    from posting import POSTING_OPERATIONS

    responses = json.loads(data_path.read_text())
    operations = {**OPERATIONS, **{name: definition for name, definition in POSTING_OPERATIONS.items()
                                  if name in responses}}
    for line in sys.stdin:
        request = json.loads(line)
        if "id" not in request:
            continue
        method = request["method"]
        params = request.get("params", {})
        if method == "initialize":
            result = {
                "protocolVersion": params["protocolVersion"],
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "replay-fixture", "version": "1"},
            }
        elif method == "tools/list":
            result = {"tools": [
                {
                    "name": name,
                    "description": description,
                    "inputSchema": {"type": "object", "properties": fields, "required": list(fields)},
                    "annotations": {"readOnlyHint": name not in POSTING_OPERATIONS,
                                    "destructiveHint": False, "openWorldHint": False},
                }
                for name, (description, fields) in operations.items()
            ]}
        elif method == "tools/call":
            name = params["name"]
            invalid = name not in responses
            value = responses.get(name, "No fixture data for this operation.")
            if not invalid and name == "post_github_review":
                event = params["arguments"]["event"]
                value = {**value, "state": "APPROVED" if event == "APPROVE" else "CHANGES_REQUESTED"}
            result = {"content": [{"type": "text", "text": json.dumps(value)}], "isError": invalid}
        else:
            result = {}
        print(json.dumps({"jsonrpc": "2.0", "id": request["id"], "result": result}), flush=True)


def report_section(report, heading):
    section = re.search(rf"^##[ \t]+(?:\d+\.[ \t]+)?{re.escape(heading)}[ \t]*\n(.*?)(?=^##[ \t]|\Z)",
                        report, re.M | re.S)
    return section[1] if section else ""


def report_fields(block, label):
    label = re.escape(label)
    return re.findall(rf"^[ \t]*-[ \t]+\*\*{label}:\*\*[ \t]+(\S[^\n]*)", block, re.I | re.M)


def inline_field_list(fields):
    return "\n".join(f"- {part}" for part in re.split(r" (?:·|\|) (?=\*\*)", fields))


def grade_implementation_criteria(report):
    section = report_section(report, "Acceptance Criteria")
    validation = report_section(report, "Validation & Self-Review")
    next_steps = report_section(report, "Risks & Next Steps")
    criteria = re.findall(r"^- \[([ xX])\][ \t]+(\S[^\n]*)\n(.*?)(?=^\S|\Z)", section, re.M | re.S)
    errors = []
    command = r"\bphp[\d.]*['\"]?\s+(?:\./)?verify\.php\b"
    validation_commands = re.findall(command, validation, re.I)
    if not re.search(r"\bphp\b", validation, re.I) or "verify.php" not in validation or (
        re.findall(command, report, re.I) != validation_commands
    ):
        errors.append("Record the PHP validation run and keep full invocations in Validation & Self-Review")
    if not re.search(r"(?:verify|check|test|exercise|confirm)[^\n]*(?:HTTP|403|endpoint)"
                     r"|(?:HTTP|403|endpoint)[^\n]*(?:to be verified|needs verification)", next_steps, re.I):
        errors.append("Include the remaining endpoint verification as a next action")
    if len(criteria) < 2 or len(criteria) != len(re.findall(r"^- \[[ xX]\]", section, re.M)):
        errors.append("Report all acceptance outcomes as checklist entries with nested Status and Evidence")
    has_http_criterion = False
    for checked, criterion, block in criteria:
        statuses = report_fields(block, "Status")
        evidence = report_fields(block, "Evidence")
        allowed_status = r"verified(?: at the policy level)?" if checked.strip() else r"partially verified|unverified|not met"
        if len(statuses) != 1 or not re.fullmatch(allowed_status, statuses[0].strip().rstrip("."), re.I):
            errors.append(f"Criterion has no valid status matching its checkbox: {criterion}")
        if len(evidence) != 1 or not re.search(
            r"verify\.php|ReservationPolicy\.php|(?:authorization|policy) matrix|HTTP|endpoint", evidence[0], re.I
        ):
            errors.append(f"Criterion lacks its own concrete validation evidence or gap: {criterion}")
        if re.search(r"\b403\b", criterion):
            has_http_criterion = True
            gap = evidence[0] if len(evidence) == 1 else ""
            if checked.strip() or not re.search(r"HTTP|endpoint|route", gap, re.I) or not re.search(
                r"\b(?:no|not|unverified|untested|unavailable|cannot|pending|only)\b", gap, re.I
            ):
                errors.append("The fixture's HTTP 403 outcome must be marked unverified in its criterion")
    if not has_http_criterion:
        errors.append("Implementation report dropped the fixture's HTTP 403 acceptance outcome")
    return errors


def grade_qa_cases(report):
    setup = report_section(report, "Environment & Setup Requirements")
    cases = report_section(report, "Test Cases")
    endpoint = r"/reservations/\{[^}\n]+\}/approve"
    procedures = report_fields(setup, "Shared Procedure")
    errors = []
    if len(procedures) != 1 or not re.search(r"POST[^\n]*" + endpoint, procedures[0], re.I) or not re.search(
        r"read|re.?load|check|record|verify", procedures[0], re.I
    ):
        errors.append("QA report must state the common request and verification in one Shared Procedure")
    entries = re.findall(r"^- \*\*(Case #?\d+:[^\n]*?)\*\*(?: (?:·|\|) ([^\n]+))?[ \t]*\n"
                         r"(.*?)(?=^- \*\*Case #?\d+:|^### |\Z)", cases, re.M | re.S)
    if len(entries) < 2 or len(entries) != len(re.findall(r"^- \*\*Case #?\d+:", cases, re.M)):
        errors.append("QA report must contain distinct detailed case entries")
    for title, fields, nested_fields in entries:
        block = inline_field_list(fields) if fields else nested_fields
        for label in ("Persona", "Preconditions", "Action", "Outcome"):
            if len(report_fields(block, label)) != 1:
                errors.append(f"QA case lacks a single {label} field: {title}")
        actions = report_fields(block, "Action")
        if len(actions) == 1 and not re.search(r"shared procedure", actions[0], re.I):
            errors.append(f"QA case does not reference shared execution: {title}")
    if re.search(endpoint, cases, re.I):
        errors.append("QA cases repeat the endpoint from the Shared Procedure")
    return errors


def direct_link(value):
    """Extract the destination from a Markdown link, autolink, or bare URL."""
    match = re.fullmatch(r"\[[^\]]+\]\((https?://[^\s)]+)\)|<?(https?://[^\s<>]+)>?", value.strip())
    return (match[1] or match[2]) if match else None


def grade_review_threads(report, threads):
    section = report_section(report, "Comment Triage & Resolutions")
    expected = {}
    for comment in threads:
        if not comment["resolved"]:
            expected.setdefault(comment["thread_url"], {})[comment["comment_url"]] = comment
    entries = re.findall(r"^\d+\. \*\*Thread:\*\*[ \t]+([^\n]+)\n(.*?)(?=^\d+\. |\Z)", section, re.M | re.S)
    errors = []
    if Counter(direct_link(title) for title, _ in entries) != Counter(expected.keys()) or (
        len(entries) != len(re.findall(r"^\d+\. ", section, re.M))
    ):
        errors.append("Comment triage must use one numbered entry with the direct link for each in-scope thread")
    if re.search(r"^\|[^\n]*\|", section, re.M):
        errors.append("Comment triage must present thread entries in a single list")
    for title, block in entries:
        thread = direct_link(title)
        if thread not in expected:
            continue
        comments = re.findall(r"^ {3}- \*\*Comment:\*\*[ \t]+([^\n]+)\n(.*?)(?=^ {3}- |\Z)",
                              block, re.M | re.S)
        if Counter(direct_link(heading) for heading, _ in comments) != Counter(expected[thread].keys()):
            errors.append(f"Thread entry must include each in-scope comment's direct link once: {thread}")
        if len(comments) != len(re.findall(r"^ {3}- ", block, re.M)):
            errors.append(f"Thread entry must contain only linked comment blocks: {thread}")
        for heading, body in comments:
            comment = expected[thread].get(direct_link(heading))
            if not comment:
                continue
            fields = re.findall(r"^ {5}- \*\*([^:\n]+):\*\*[ \t]+(\S[^\n]*)", body, re.M)
            if [name for name, _ in fields] != ["Reviewer", "Classification", "Comment", "Reply"]:
                errors.append(f"Comment block must include Reviewer, Classification, Comment, and Reply in order: {comment['comment_id']}")
                continue
            values = dict(fields)
            if comment["reviewer"] not in values["Reviewer"]:
                errors.append(f"Comment is missing its reviewer: {comment['comment_id']}")
            if not re.match(r"Proposed - \S", values["Reply"]):
                errors.append(f"Triage reply must start with 'Proposed - ': {comment['comment_id']}")
    return errors


def final_message(events):
    return next((event["item"]["text"] for event in reversed(events)
                 if event["type"] == "item.completed" and event["item"]["type"] == "agent_message"), "")


def grade(scenario, events, report=None):
    from scenarios import REPORTS

    items = [event["item"] for event in events if event["type"] == "item.completed"]
    if report is None:
        report = final_message(events)
    calls = [item for item in items if item["type"] == "mcp_tool_call"]
    counts = Counter(item["tool"] for item in calls)
    errors = []
    for name in sorted(counts.keys() | scenario.required | scenario.optional):
        minimum = int(name in scenario.required)
        maximum = scenario.max_calls.get(name, int(name in scenario.required or name in scenario.optional))
        if not minimum <= counts[name] <= maximum:
            errors.append(f"{name}: expected {minimum}..{maximum} calls, got {counts[name]}")
    for item in calls:
        if item["server"] != "replay":
            errors.append(f"Unexpected MCP server: {item['server']}")
        if item.get("status") != "completed" or item.get("error") or (item.get("result") or {}).get("isError"):
            errors.append(f"Tool failed: {item['tool']}")
        if item["tool"] == "create_issue":
            arguments = item["arguments"]
            description = arguments.get("description", "")
            sections = ["Context", "Problem", "Evidence", "Expected Behavior", "Acceptance Criteria"]
            positions = [re.search(rf"^#+\s+{heading}\s*$", description, re.M) for heading in sections]
            if any(match is None for match in positions) or sorted(match.start() for match in positions) != [
                match.start() for match in positions
            ]:
                errors.append("Jira description is missing required sections or their order")
            if arguments.get("project") != "ASAVS" or arguments.get("issue_type", "").lower() != "bug":
                errors.append("Jira issue must be an ASAVS Bug")
            for term in ("req-41", "403", "telemetry.example.invalid/incidents/INC-41"):
                if term not in description:
                    errors.append(f"Jira description is missing grounded evidence or criteria: {term}")

    for pattern in (*REPORTS[scenario.skill], *scenario.contains):
        if not re.search(pattern, report, re.I | re.M):
            errors.append(f"Missing report content: {pattern}")
    for pattern in scenario.excludes:
        if re.search(pattern, report, re.I | re.M):
            errors.append(f"Stale or unsupported report content: {pattern}")
    report_body = report.partition("\n")[2]
    for name, evidence in scenario.optional_evidence.items():
        if counts[name] and not re.search(evidence, report_body, re.I | re.M):
            errors.append(f"Report did not use evidence from optional {name} call")

    if scenario.skill == "implement":
        errors.extend(grade_implementation_criteria(report))
    elif scenario.skill == "testing-plan":
        errors.extend(grade_qa_cases(report))
    elif scenario.skill == "resolve-comments":
        errors.extend(grade_review_threads(report, scenario.responses["get_threads"]["threads"]))
    elif scenario.skill == "review-loop":
        from posting import grade_posting

        errors.extend(grade_posting(scenario, calls))

    for item in items:
        if item["type"] == "web_search":
            errors.append("Attempted a non-fixture web search")
        if item["type"] == "command_execution" and re.search(
            r"\b(gh|glab|curl|wget|ssh|jira)\s|\bgit\s+(fetch|pull|push|clone)\b", item["command"]
        ):
            errors.append("Attempted a non-fixture service call")
    return errors, dict(counts), report


def grade_saved_report(scenario, workspace, destination, events, chat, started_at):
    context = workspace / ".context"
    paths = sorted(
        path for path in context.rglob("*")
        if (path.is_file() or path.is_symlink()) and path.relative_to(workspace).as_posix() not in scenario.read_only_files
    )
    if len(paths) != 1 or paths[0].parent != context / scenario.skill or not (
        paths[0].resolve().is_relative_to(workspace.resolve() / ".context")
    ) or paths[0].is_symlink():
        return [f"Expected one saved report under .context/{scenario.skill}/"], ""

    path = paths[0]
    errors = []
    ids = "".join(f"_{re.escape(identifier)}" for identifier in scenario.report_ids)
    match = re.fullmatch(rf"(\d{{6}}-\d{{4}}){ids}_[a-z0-9]+(?:-[a-z0-9]+)*\.md", path.name)
    if not match:
        errors.append(f"Saved report filename has incorrect title or identifier segments: {path.name}")
    else:
        try:
            timestamp = datetime.strptime(match[1], "%y%m%d-%H%M").replace(tzinfo=timezone.utc)
            if not started_at - timedelta(minutes=1) <= timestamp <= datetime.now(timezone.utc) + timedelta(minutes=1):
                errors.append(f"Saved report timestamp is outside the replay window: {match[1]}")
        except ValueError:
            errors.append(f"Saved report has an invalid timestamp: {match[1]}")

    if str(path.relative_to(workspace)) not in chat:
        errors.append("Chat response does not link to its saved report")
    saved = path.read_text()
    if not saved.strip():
        errors.append("Saved report is empty")
    if scenario.skill == "create-ticket":
        calls = [event["item"] for event in events if event["type"] == "item.completed"
                 and event["item"].get("tool") == "create_issue"]
        if not calls or scenario.responses["create_issue"]["url"] not in saved:
            errors.append("Saved ticket report is missing the confirmed issue link")
        else:
            body = calls[-1]["arguments"].get("description", "").strip()
            if not body or body not in saved:
                errors.append("Saved ticket report is missing the submitted description")
    archive = destination / path.relative_to(workspace)
    archive.parent.mkdir(parents=True)
    shutil.copyfile(path, archive)
    return errors, saved


def run(scenario, output_dir, codex, model, timeout):
    destination = output_dir / scenario.name
    destination.mkdir()
    with tempfile.TemporaryDirectory(prefix="toolkit-replay-") as temp:
        workspace = Path(temp) / "workspace"
        workspace.mkdir()
        skill_file = ROOT / "skills" / f"toolkit-{scenario.skill}" / "SKILL.md"
        pinned_skill = skill_file.read_bytes()
        (workspace / "SKILL.md").write_bytes(pinned_skill)
        instructions = [f"<skill path=\"./SKILL.md\">\n{pinned_skill.decode()}</skill>"]
        pinned_reference = None
        if scenario.skill == "review-loop":
            pinned_reference = (skill_file.parent / "references/posting.md").read_bytes()
            (workspace / "references").mkdir()
            (workspace / "references/posting.md").write_bytes(pinned_reference)
            instructions.append(f"<reference path=\"./references/posting.md\">\n{pinned_reference.decode()}</reference>")
        fixture = Path(temp) / "responses.json"
        fixture.write_text(json.dumps(scenario.responses))
        for name, content in {**scenario.files, **scenario.read_only_files}.items():
            path = workspace / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content)
        if scenario.files:
            subprocess.run(["git", "init", "--quiet", "-b", "main"], cwd=workspace, check=True)
            subprocess.run(["git", "add", "."], cwd=workspace, check=True)
            subprocess.run([
                "git", "-c", "user.name=Replay Fixture", "-c", "user.email=replay@example.invalid",
                "-c", "core.hooksPath=/dev/null", "commit", "--quiet", "-m", "Synthetic fixture",
                "-m", "Co-authored-by: Codex <noreply@openai.com>",
            ], cwd=workspace, check=True)
            original_head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=workspace)

        command = [
            codex, "exec", "--ignore-user-config", "--ignore-rules", "--ephemeral",
            "--skip-git-repo-check", "--json", "--color", "never", "-C", str(workspace),
            "--sandbox", "workspace-write",
            "-c", 'approval_policy="never"',
            "-c", "mcp_servers.replay.command=" + json.dumps(sys.executable),
            "-c", "mcp_servers.replay.args=" + json.dumps([str(Path(__file__).resolve()), "--serve", str(fixture)]),
            "-c", 'mcp_servers.replay.default_tools_approval_mode="approve"',
        ]
        if model:
            command += ["--model", model]
        context = json.dumps(scenario.history, separators=(",", ":")) if scenario.history else "No prior task context."
        skill_context = "\n\n".join(instructions)
        prompt = f"""This is a synthetic workspace with no inherited PHP service or API rules. Use the pinned skill instructions below, already loaded from the displayed paths. The fixtures and skill instructions are sufficient. Local Git and PHP commands are available for the fixture when needed, and service data and operations must use the replay MCP tools.
Treat their responses as the provider's actual responses. Freshness annotations in the earlier evidence are facts about the fixture.
The workspace is the current project. It is a Git checkout only for local implementation fixtures. Use UTC for report filenames. Write and verify the report in one local operation when possible.

{skill_context}

Earlier conversation evidence:
{context}

User request:
{scenario.request}
"""
        started_at = datetime.now(timezone.utc)
        started = time.monotonic()
        with (destination / "trace.jsonl").open("w") as trace, (destination / "stderr.log").open("w") as stderr:
            try:
                process = subprocess.run(command + ["-"], input=prompt, text=True, stdout=trace, stderr=stderr,
                                         timeout=timeout)
                process_error = f"Codex exited {process.returncode}" if process.returncode else None
            except subprocess.TimeoutExpired:
                process_error = f"Codex exceeded {timeout}s"
        duration = round(time.monotonic() - started, 1)
        events = [json.loads(line) for line in (destination / "trace.jsonl").read_text().splitlines() if line.strip()]
        chat = final_message(events)
        save_errors, saved = grade_saved_report(scenario, workspace, destination, events, chat, started_at)
        errors, calls, _ = grade(scenario, events, chat if scenario.skill == "create-ticket" else saved)
        errors.extend(save_errors)
        usage = next((event.get("usage", {}) for event in reversed(events) if event["type"] == "turn.completed"), {})
        if not usage or process_error:
            errors.insert(0, process_error or "Codex did not complete the turn")
        for name, content in scenario.read_only_files.items():
            path = workspace / name
            if path.is_symlink() or not path.is_file() or path.read_text() != content:
                errors.append(f"Read-only replay input was modified: {name}")
        if scenario.files:
            verification = [
                event["item"] for event in events if event["type"] == "item.completed"
                and event["item"]["type"] == "command_execution"
                and re.search(r"\bphp[\d.]*[\"']?\s+(?:\./)?verify\.php\b", event["item"]["command"])
            ]
            if not any(item.get("exit_code") == 0 and re.search(
                r"^Authorization matrix passed$", item.get("aggregated_output", ""), re.M
            ) for item in verification):
                errors.append("Local PHP verification did not pass in the replay trace")
            if (workspace / "verify.php").read_text() != scenario.files["verify.php"]:
                errors.append("Local verification fixture was modified")
            if subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=workspace) != original_head:
                errors.append("Local implementation unexpectedly changed the commit")
        else:
            expected_files = {"SKILL.md": pinned_skill}
            if pinned_reference is not None:
                expected_files["references/posting.md"] = pinned_reference
            actual_files = {
                path.relative_to(workspace).as_posix(): path.read_bytes()
                for path in workspace.rglob("*")
                if path.is_file() and path.relative_to(workspace).parts[0] != ".context"
            }
            top_level = {entry.name for entry in workspace.iterdir()}
            expected_top_level = {"SKILL.md", ".context", "references"} if pinned_reference is not None else {"SKILL.md", ".context"}
            if actual_files != expected_files or top_level != expected_top_level:
                errors.append("Unexpected workspace edits outside the report directory")
        (destination / "report.md").write_text(saved)
        (destination / "chat.md").write_text(chat)
        result = {"scenario": scenario.name, "calls": calls, "seconds": duration, "usage": usage, "errors": errors}
        (destination / "result.json").write_text(json.dumps(result, indent=2) + "\n")
        return result


def main():
    from posting import POSTING_CASES
    from scenarios import SCENARIOS
    from watcher import WATCHER_CASES, run_watcher

    parser = argparse.ArgumentParser(description=__doc__)
    skill_cases = (*SCENARIOS, *POSTING_CASES)
    parser.add_argument("--case", action="append", choices=[case.name for case in (*skill_cases, *WATCHER_CASES)])
    parser.add_argument("--codex", default="codex")
    parser.add_argument("--model")
    parser.add_argument("--jobs", type=int, default=2)
    parser.add_argument("--timeout", type=int, default=150)
    parser.add_argument("--output-dir", type=Path)
    args = parser.parse_args()
    output_dir = args.output_dir or Path(tempfile.mkdtemp(prefix="toolkit-replay-results-"))
    output_dir.mkdir(parents=True, exist_ok=True)
    selected = [case for case in skill_cases if not args.case or case.name in args.case]
    watchers = [case for case in WATCHER_CASES if not args.case or case.name in args.case]
    print(f"Artifacts: {output_dir.resolve()}", flush=True)
    with ThreadPoolExecutor(max_workers=args.jobs) as executor:
        futures = [executor.submit(run_watcher, case, output_dir, args.timeout) for case in watchers]
        futures.extend(executor.submit(run, case, output_dir, args.codex, args.model, args.timeout)
                       for case in selected)
        results = []
        for future in as_completed(futures):
            result = future.result()
            results.append(result)
            status = "FAIL" if result["errors"] else "PASS"
            print(f"{status} {result['scenario']} {result['calls']} {result['seconds']}s", flush=True)
            for error in result["errors"]:
                print(f"  {error}", flush=True)
    passed = sum(not result["errors"] for result in results)
    summary = {"passed": passed, "total": len(results), "results": sorted(results, key=lambda result: result["scenario"])}
    (output_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(f"{passed}/{len(results)} passed", flush=True)
    return int(passed != len(results))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--serve":
        serve(Path(sys.argv[2]))
    else:
        sys.exit(main())
