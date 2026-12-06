"""Replay toolkit skills against synthetic service responses with Codex CLI."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from hashlib import sha256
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
    responses = json.loads(data_path.read_text())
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
                    "annotations": {"readOnlyHint": True, "destructiveHint": False, "openWorldHint": False},
                }
                for name, (description, fields) in OPERATIONS.items()
            ]}
        elif method == "tools/call":
            name = params["name"]
            invalid = name not in responses
            value = responses.get(name, "No fixture data for this operation.")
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
    return "\n".join(f"- {part}" for part in fields.split(" · "))


def grade_implementation_criteria(report):
    section = report_section(report, "Acceptance Criteria")
    validation = report_section(report, "Validation & Self-Review")
    next_steps = report_section(report, "Risks & Next Steps")
    criteria = re.findall(r"^- \[([ xX])\][ \t]+([^\n]+?) · ([^\n]+)$", section, re.M)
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
        errors.append("Report all acceptance outcomes in compact checklist entries")
    has_http_criterion = False
    for checked, criterion, fields in criteria:
        block = inline_field_list(fields)
        statuses = report_fields(block, "Status")
        evidence = report_fields(block, "Evidence")
        allowed_status = r"verified(?: at the policy level)?" if checked.strip() else r"partially verified|unverified|not met"
        if len(statuses) != 1 or not re.fullmatch(allowed_status, statuses[0].strip().rstrip("."), re.I):
            errors.append(f"Criterion has no valid status matching its checkbox: {criterion}")
        if len(evidence) != 1 or not re.search(r"verify\.php|ReservationPolicy\.php|HTTP|endpoint", evidence[0], re.I):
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
    entries = re.findall(r"^- \*\*(Case #?\d+:[^\n]*?)\*\* · ([^\n]+)$", cases, re.M)
    if len(entries) < 2 or len(entries) != len(re.findall(r"^- \*\*Case #?\d+:", cases, re.M)):
        errors.append("QA report must put each detailed case on one line with its four fields")
    for title, fields in entries:
        block = inline_field_list(fields)
        for label in ("Persona", "Preconditions", "Action", "Outcome"):
            if len(report_fields(block, label)) != 1:
                errors.append(f"QA case lacks a single {label} field: {title}")
        actions = report_fields(block, "Action")
        if len(actions) == 1 and not re.search(r"shared procedure", actions[0], re.I):
            errors.append(f"QA case does not reference shared execution: {title}")
    if re.search(endpoint, cases, re.I):
        errors.append("QA cases repeat the endpoint from the Shared Procedure")
    return errors


def grade_review_threads(report, threads):
    section = report_section(report, "Comment Triage & Resolutions")
    expected = {}
    for comment in threads:
        if not comment["resolved"]:
            expected.setdefault(comment["thread_id"], {})[comment["comment_id"]] = comment
    entries = re.findall(r"^\d+\. \*\*Thread:\*\*[ \t]+([^\n]+)\n(.*?)(?=^\d+\. |\Z)", section, re.M | re.S)
    thread_ids = [thread for title, _ in entries for thread in re.findall(r"\bthread-\d+\b", title)]
    errors = []
    if Counter(thread_ids) != Counter(expected.keys()) or len(entries) != len(re.findall(r"^\d+\. ", section, re.M)):
        errors.append("Comment triage must use one numbered entry per in-scope thread")
    if re.search(r"^\|[^\n]*\|", section, re.M):
        errors.append("Comment triage must present thread entries in a single list")
    for title, block in entries:
        thread = next((thread for thread in expected if re.search(rf"\b{thread}\b", title)), None)
        if not thread:
            continue
        if not report_fields(block, "Location") or not any(
            re.match(r"open\b", state, re.I) for state in report_fields(block, "Thread State")
        ):
            errors.append(f"Thread entry must include its location and actual open state: {thread}")
        comments = re.findall(r"^[ \t]+- \*\*Comment ID:\*\*[ \t]+([^\n]+)\n(.*?)(?=^[ \t]+- \*\*Comment ID:\*\*|\Z)",
                              block, re.M | re.S)
        ids = [comment for heading, _ in comments for comment in re.findall(r"\bcomment-\d+\b", heading)]
        if Counter(ids) != Counter(expected[thread].keys()):
            errors.append(f"Thread entry must include each in-scope comment once: {thread}")
        for heading, comment_body in comments:
            comment = next((value for cid, value in expected[thread].items() if re.search(rf"\b{cid}\b", heading)), None)
            if not comment:
                continue
            for field in ("Reviewer", "Classification", "Comment", "Reply", "Resolution"):
                if len(report_fields(comment_body, field)) != 1:
                    errors.append(f"Comment lacks a single {field} field: {comment['comment_id']}")
            if not any(comment["reviewer"] in reviewer for reviewer in report_fields(comment_body, "Reviewer")):
                errors.append(f"Comment is missing its reviewer: {comment['comment_id']}")
            if not any(re.match(r"proposed\b", reply, re.I) for reply in report_fields(comment_body, "Reply")):
                errors.append(f"Triage reply must be marked proposed: {comment['comment_id']}")
    return errors


def grade(scenario, events):
    from scenarios import REPORTS, TICKET_SUFFIX_SHA256

    items = [event["item"] for event in events if event["type"] == "item.completed"]
    messages = [item["text"] for item in items if item["type"] == "agent_message"]
    report = messages[-1] if messages else ""
    calls = [item for item in items if item["type"] == "mcp_tool_call"]
    counts = Counter(item["tool"] for item in calls)
    errors = []
    for name in sorted(counts.keys() | scenario.required | scenario.optional):
        minimum = int(name in scenario.required)
        maximum = int(name in scenario.required or name in scenario.optional)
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
            start = description.find("------\n\n### Testing Plans")
            if start < 0 or sha256(description[start:].rstrip("\n").encode()).hexdigest() != TICKET_SUFFIX_SHA256:
                errors.append("Jira description changed the required boilerplate")
            if arguments.get("project") != "ASAVS" or arguments.get("issue_type", "").lower() != "bug":
                errors.append("Jira issue must be an ASAVS Bug")
            ticket_body = description[:start] if start >= 0 else description
            for term in ("req-41", "403", "telemetry.example.invalid/incidents/INC-41"):
                if term not in ticket_body:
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

    for item in items:
        if item["type"] == "web_search":
            errors.append("Attempted a non-fixture web search")
        if item["type"] == "command_execution" and re.search(
            r"\b(gh|glab|curl|wget|ssh|jira)\s|\bgit\s+(fetch|pull|push|clone)\b", item["command"]
        ):
            errors.append("Attempted a non-fixture service call")
    return errors, dict(counts), report


def run(scenario, output_dir, codex, model, timeout):
    destination = output_dir / scenario.name
    destination.mkdir()
    with tempfile.TemporaryDirectory(prefix="toolkit-replay-") as temp:
        workspace = Path(temp) / "workspace"
        workspace.mkdir()
        skill_file = ROOT / "skills" / f"toolkit-{scenario.skill}" / "SKILL.md"
        shutil.copyfile(skill_file, workspace / "SKILL.md")
        fixture = Path(temp) / "responses.json"
        fixture.write_text(json.dumps(scenario.responses))
        for name, content in scenario.files.items():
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
            "--sandbox", "workspace-write" if scenario.files else "read-only",
            "-c", 'approval_policy="never"',
            "-c", "mcp_servers.replay.command=" + json.dumps(sys.executable),
            "-c", "mcp_servers.replay.args=" + json.dumps([str(Path(__file__).resolve()), "--serve", str(fixture)]),
            "-c", 'mcp_servers.replay.default_tools_approval_mode="approve"',
        ]
        if model:
            command += ["--model", model]
        context = json.dumps(scenario.history, indent=2) if scenario.history else "No prior task context."
        prompt = f"""For skill instructions, read only the pinned copy at ./SKILL.md.
This is a synthetic workspace. For service data and operations, use only the replay MCP tools.
Treat their responses as the provider's actual responses. Run normal local Git and PHP commands if needed.
The earlier conversation evidence contains replayed tool results and messages from prior skills in this chat. Its freshness annotations are facts about the fixture.

Earlier conversation evidence:
{context}

User request:
{scenario.request}
"""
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
        errors, calls, report = grade(scenario, events)
        usage = next((event.get("usage", {}) for event in reversed(events) if event["type"] == "turn.completed"), {})
        if not usage or process_error:
            errors.insert(0, process_error or "Codex did not complete the turn")
        if scenario.files:
            verification = [
                event["item"] for event in events if event["type"] == "item.completed"
                and event["item"]["type"] == "command_execution"
                and re.search(r"\bphp[\d.]*[\"']?\s+(?:\./)?verify\.php\b", event["item"]["command"])
            ]
            if not verification or verification[-1].get("exit_code") != 0 or (
                "Authorization matrix passed" not in verification[-1].get("aggregated_output", "")
            ):
                errors.append("Local PHP verification did not pass in the replay trace")
            if (workspace / "verify.php").read_text() != scenario.files["verify.php"]:
                errors.append("Local verification fixture was modified")
            if subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=workspace) != original_head:
                errors.append("Local implementation unexpectedly changed the commit")
        (destination / "report.md").write_text(report)
        result = {"scenario": scenario.name, "calls": calls, "seconds": duration, "usage": usage, "errors": errors}
        (destination / "result.json").write_text(json.dumps(result, indent=2) + "\n")
        return result


def main():
    from scenarios import SCENARIOS

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", action="append", choices=[case.name for case in SCENARIOS])
    parser.add_argument("--codex", default="codex")
    parser.add_argument("--model")
    parser.add_argument("--jobs", type=int, default=2)
    parser.add_argument("--timeout", type=int, default=150)
    parser.add_argument("--output-dir", type=Path)
    args = parser.parse_args()
    output_dir = args.output_dir or Path(tempfile.mkdtemp(prefix="toolkit-replay-results-"))
    output_dir.mkdir(parents=True, exist_ok=True)
    selected = [case for case in SCENARIOS if not args.case or case.name in args.case]
    print(f"Artifacts: {output_dir.resolve()}", flush=True)
    with ThreadPoolExecutor(max_workers=args.jobs) as executor:
        futures = [executor.submit(run, case, output_dir, args.codex, args.model, args.timeout) for case in selected]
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
