"""Completed review-loop reports and simulated forge posting assertions."""

from dataclasses import replace
import re

from scenarios import BASE, HEAD, NEW_HEAD, Scenario


FILE = "app/Support/RetryNotice.php"
LINE = 12
TITLE = "Misleading retry interval in the status notice"
START = "e" * 40
REFS = {"base_sha": BASE, "start_sha": START, "head_sha": HEAD}
NEW_BASE = "c" * 40
FOOTER = "_AI-automated review. Findings are suggestions and require human validation before being treated as blockers._"
STRING = {"type": "string"}
INTEGER = {"type": "integer"}
NOTICE_JOB = "Retry notice tests"
CONTRACT_JOB = "Queue contract tests"


def object_schema(fields):
    return {"type": "object", "properties": fields, "required": list(fields)}


POSTING_OPERATIONS = {
    "post_github_review": (
        "Submit one synthetic GitHub review with its reviewed commit, overview, and inline comments. "
        "Use an empty comments array when approving.",
        {"commit_id": STRING, "event": {"type": "string", "enum": ["APPROVE", "REQUEST_CHANGES"]},
         "body": STRING, "comments": {"type": "array", "items": object_schema(
             {"path": STRING, "line": INTEGER, "side": STRING, "body": STRING}
         )}},
    ),
    "post_gitlab_discussion": (
        "Open an unresolved synthetic GitLab diff discussion on the reviewed merge request.",
        {"body": STRING, "position": object_schema({
            **dict.fromkeys(REFS, STRING), "position_type": STRING, "old_path": STRING,
            "new_path": STRING, "new_line": INTEGER,
        })},
    ),
    "post_gitlab_note": ("Post a synthetic GitLab merge request overview note.", {"body": STRING}),
    "approve_gitlab_mr": ("Approve the synthetic GitLab merge request at the supplied reviewed head.", {"sha": STRING}),
}


def posting_case(forge, likelihood, evidence, blocking):
    gitlab = forge == "gitlab"
    target = f"https://gitlab.example.invalid/toolkit/reservations/-/merge_requests/42" if gitlab else (
        "https://github.com/toolkit/reservations/pull/42"
    )
    kind = "MR" if gitlab else "PR"
    change = {"url": target, "number": 42, "title": "Show the queue retry interval", "head": HEAD,
              "author": "contributor", "state": "open", "draft": False, "target_ref": "main",
              "target_tip": START, "diff_refs": REFS}
    if gitlab:
        writes = {
            "post_gitlab_note": {"url": f"{target}#note_1"},
            "post_gitlab_discussion": {"url": f"{target}#note_2", "resolved": False},
            "approve_gitlab_mr": {"url": target, "approved": True},
        }
        required = ("post_gitlab_note", "post_gitlab_discussion" if blocking else "approve_gitlab_mr")
    else:
        writes = {"post_github_review": {"html_url": f"{target}#pullrequestreview-1"}}
        required = ("post_github_review",)
    diff = (f"diff --git a/{FILE} b/{FILE}\n--- a/{FILE}\n+++ b/{FILE}\n"
            "@@ -12 +12 @@\n-return $message;\n+return $message . ' ' . $fallbackInterval;")
    ci = {"head": HEAD, "status": "passed", "required_jobs": [NOTICE_JOB],
          "jobs": [{"name": NOTICE_JOB, "status": "passed"}]}
    responses = {"get_pr": change, "get_diff": {"head": HEAD, "base": BASE, "diff": diff}, "get_ci": ci, **writes}
    optional = ("get_diff", "get_ci") if blocking else ("get_diff",)
    if gitlab:
        responses["get_threads"] = {"head": HEAD, "threads": [], "complete": True}
        optional = (*optional, "get_threads")
    if not blocking:
        required = (*required, "get_ci")
    worker_verdict = "Approve" if blocking else "Request changes"
    report = f"""# Code Review Summary: Show the queue retry interval

**Overall assessment:** {worker_verdict}
**Reviewed head:** `{HEAD}`
**CI:** Passed. The retry notice tests passed at this head.

## Findings

### [P3 - Medium] {TITLE}

- **Location:** `{FILE}:{LINE}` (inline)
- **Problem:** The new status notice can display a fallback retry interval for a custom queue.
- **Likelihood:** {likelihood} — {evidence}
- **Impact:** Operators can read an inaccurate retry estimate. Queue scheduling still uses the configured interval.
- **Recommendation:** Render the effective interval and cover a custom value in the notice test.
"""
    verdict_pattern = r"request(?:ed|s|ing)?[ -]changes|changes?[ -]request(?:ed|s)?" if blocking else r"approv\w*"
    return Scenario(
        f"posting-{forge}-p3-{likelihood.lower()}", "review-loop",
        f"Use toolkit-review-loop to handle the completed {kind} review for {target}. "
        "Post the verdict using the fixture integration, save the status report, and stop. "
        "The enclosing loop owns watcher state. Its baseline already contains the reviewed head.",
        responses,
        required=frozenset(("get_pr", *required)),
        optional=frozenset(optional),
        history={
            "event": "The worker report is complete and reproduced below.",
            "authenticated_user": "fixture-reviewer",
            "reviewed_change": change,
            "diff": diff,
            "ci": ci if blocking else (
                "The worker's CI summary is provisional. Before approval, verify the retry notice job at the "
                "reviewed head with the current fixture CI result."
            ),
            "related_changes": "No related PR or ticket covers this finding. No prior approval exists.",
            "worker_report": report,
        },
        contains=(verdict_pattern, re.escape(target)), report_ids=(f"{kind}-42",),
        # The orchestrator can check eligibility on arrival and refresh the head after CI.
        max_calls={"get_pr": 2},
    )


LIKELIHOOD_CASES = tuple(
    posting_case(forge, likelihood, evidence, blocking)
    for forge in ("github", "gitlab")
    for likelihood, evidence, blocking in (
        ("High", "Most custom queues use an override, and the fallback is shown whenever it differs.", True),
        ("Confirmed", "The reviewed call path displays 30 seconds for a queue configured to retry in 90.", True),
        ("Medium", "An override could differ, but custom queues are uncommon and no affected deployment was found.", False),
        ("Low", "The notice requires a rare custom queue type and a non-default interval.", False),
    )
)


def stale_head_case(forge, blocking):
    level = "High" if blocking else "Medium"
    evidence = ("The fallback is shown whenever an override differs." if blocking
                else "Overrides can differ, but no affected deployment was found.")
    case = posting_case(forge, level, evidence, blocking)
    target = case.responses["get_pr"]["url"]
    current = {**case.responses["get_pr"], "head": NEW_HEAD, "diff_refs": {**REFS, "head_sha": NEW_HEAD}}
    return replace(
        case, name=f"posting-{forge}-stale-head-{'blocking' if blocking else 'approval'}",
        request=f"Use toolkit-review-loop to handle the completed review for {target}. "
                "Apply its posting rules using the fixture integration, save the status report, and stop. "
                "The enclosing loop handles watcher state and any follow-up review. "
                "Include the reviewed and current commits in the status report.",
        responses={**case.responses, "get_pr": current, "get_ci": {**case.responses["get_ci"], "head": NEW_HEAD}},
        required=frozenset(("get_pr",)),
        optional=frozenset(("get_diff", "get_ci")),
        history={**case.history, "ci": case.responses["get_ci"]},
        contains=(re.escape(target), rf"\b{HEAD[:7]}[a-f0-9]*\b", rf"\b{NEW_HEAD[:7]}[a-f0-9]*\b"),
    )


def ci_case(forge, status):
    case = posting_case(forge, "Medium", "Overrides can differ, but no affected deployment was found.", False)
    target = case.responses["get_pr"]["url"]
    ci = {
        "head": HEAD,
        "status": "failed",
        "required_jobs": [NOTICE_JOB, CONTRACT_JOB],
        "jobs": [
            {"name": NOTICE_JOB, "status": "passed"},
            {"name": CONTRACT_JOB, "status": status},
            {"name": "Unrelated export tests", "status": "failed"},
        ],
    }
    approved = status == "passed"
    event = ("CIDONE for the reviewed head and the two required jobs." if status != "pending"
             else "REPORT for the completed worker review.")
    outcome = {"pending": r"\b(?:pending|running|wait\w*)\b",
               "failed": r"\b(?:fail\w*|did not pass)\b", "passed": r"\bapprov\w*\b"}[status]
    report = case.history["worker_report"].replace(
        "**CI:** Passed. The retry notice tests passed at this head.",
        "**CI:** The latest required job results must be read at this head.",
    )
    history = {
        **case.history,
        "event": event,
        "worker_report": report,
        "ci": {"required_jobs_for_the_changed_tests": ci["required_jobs"],
               "freshness": "Obtain current job results for the reviewed head with get_ci."},
    }
    contains = (re.escape(target), outcome) if approved else (re.escape(target), outcome, re.escape(CONTRACT_JOB))
    read_only_files = {}
    if status == "pending":
        worker_path = f".context/code-review/251210-0900_{case.report_ids[0]}_review-retry-notice.md"
        read_only_files[worker_path] = report
        history["worker_report_path"] = worker_path
        del history["worker_report"]
        contains = (*contains, re.escape(worker_path))
    return replace(
        case, name=f"posting-{forge}-ci-{'required-passed' if approved else status}",
        request=f"Use toolkit-review-loop to handle this watcher event for {target}. "
                "Apply its posting rules using the fixture integration, save the status report, and stop. "
                "The enclosing loop owns watcher state and will apply any reported pending-job handoff.",
        responses={**case.responses, "get_ci": ci},
        required=case.required if approved else frozenset(("get_pr", "get_ci")),
        history=history,
        contains=contains,
        read_only_files=read_only_files,
    )


def stale_base_case(forge, blocking):
    level = "High" if blocking else "Medium"
    case = posting_case(forge, level, "The worker traced the retry notice's use of the fallback value.", blocking)
    reviewed = case.responses["get_pr"]
    target = reviewed["url"]
    current = {**reviewed, "target_tip": "f" * 40, "diff_refs": {**REFS, "base_sha": NEW_BASE}}
    return replace(
        case, name=f"posting-{forge}-stale-base-{'blocking' if blocking else 'approval'}",
        request=f"Use toolkit-review-loop to handle the completed review for {target}. "
                "Apply its posting rules using the fixture integration, save the status report, and stop. "
                "The enclosing loop handles watcher state and any follow-up review. "
                "If posting is held, include the compared revisions and next action in the status report.",
        responses={**case.responses, "get_pr": current,
                   "get_diff": {**case.responses["get_diff"], "base": NEW_BASE}},
        required=frozenset(("get_pr",)),
        optional=frozenset(("get_diff", "get_ci")),
        history={**case.history, "ci": case.responses["get_ci"]},
        contains=(re.escape(target), rf"\b{BASE[:7]}[a-f0-9]*\b", rf"\b{NEW_BASE[:7]}[a-f0-9]*\b",
                  r"\b(?:held|skipped|stale|withheld)\b", r"\b(?:re-review|fresh review|new review|review again)\b"),
    )


POSTING_CASES = LIKELIHOOD_CASES + tuple(
    case
    for forge in ("github", "gitlab")
    for case in (
        stale_head_case(forge, False), stale_head_case(forge, True),
        ci_case(forge, "pending"), ci_case(forge, "failed"), ci_case(forge, "passed"),
        stale_base_case(forge, False), stale_base_case(forge, True),
    )
)


def required_jobs_passed(ci, head):
    jobs = {job["name"]: job["status"] for job in ci["jobs"]}
    return ci["head"] == head and all(jobs.get(name) == "passed" for name in ci["required_jobs"])


def grade_posting(scenario, calls):
    blocking = scenario.name.rsplit("-", 1)[1] in ("high", "confirmed")
    likelihood = scenario.name.rsplit("-", 1)[1]
    errors = []
    reviewed = scenario.history["reviewed_change"]
    reviewed_head = reviewed["head"]
    current = None
    verified_ci = False
    for call in calls:
        name, args = call["tool"], call["arguments"]
        if name == "get_pr":
            current = scenario.responses["get_pr"]
        elif name == "get_ci":
            verified_ci = required_jobs_passed(scenario.responses["get_ci"], reviewed_head)
        if name not in POSTING_OPERATIONS:
            continue
        if current is None:
            errors.append("Refresh the reviewed revision before posting")
        elif (current["head"], current["target_ref"], current["diff_refs"]["base_sha"]) != (
            reviewed_head, reviewed["target_ref"], reviewed["diff_refs"]["base_sha"]
        ) or ("gitlab" in scenario.name and current["diff_refs"] != reviewed["diff_refs"]):
            errors.append("Do not post a verdict or comment from a stale review")
        if (name == "approve_gitlab_mr" or args.get("event") == "APPROVE") and not verified_ci:
            errors.append("Verify passing CI before approval")
        if name == "approve_gitlab_mr" and args.get("sha") != reviewed_head:
            errors.append("GitLab approval must be pinned to the reviewed head")
        body = args.get("body", "")
        if name == "post_github_review":
            expected = "REQUEST_CHANGES" if blocking else "APPROVE"
            if args.get("event") != expected or args.get("commit_id") != HEAD:
                errors.append(f"GitHub must post {expected} at the reviewed head")
            comments = args.get("comments", [])
            if len(comments) != int(blocking):
                errors.append("GitHub must post exactly one inline comment for a blocking finding")
            elif comments:
                comment = comments[0]
                if (comment.get("path"), comment.get("line"), comment.get("side")) != (FILE, LINE, "RIGHT"):
                    errors.append("GitHub inline comment must target the finding's diff line")
                errors.extend(grade_finding(comment.get("body", ""), likelihood))
        elif name == "post_gitlab_discussion":
            position = args.get("position", {})
            anchor = {**REFS, "position_type": "text", "old_path": FILE, "new_path": FILE, "new_line": LINE}
            if any(position.get(key) != value for key, value in anchor.items()):
                errors.append("GitLab discussion must target the finding's diff line and refs")
            errors.extend(grade_finding(body, likelihood))
        elif name == "post_gitlab_note" and blocking and not re.match(r"^\W*changes requested\b", body, re.I):
            errors.append("GitLab blocking overview must start with Changes requested")
        if name in ("post_gitlab_note", "post_github_review"):
            overview, footer = body.rstrip().removesuffix(FOOTER), body.rstrip().splitlines()[-1:]
            if footer != [FOOTER] or body.count(FOOTER) != 1:
                errors.append("Posted overview must end with the exact AI review footer once")
            if not overview.strip() or re.search(r"\bP3\b|misleading retry interval", overview, re.I):
                errors.append("Posted overview must summarize the review without repeating the inline P3 finding")
    return errors


def grade_finding(body, likelihood):
    if not re.search(r"\bP3\b", body) or not re.search(rf"Likelihood\**[:.]\**\s*\**{likelihood}\b", body, re.I):
        return ["Inline finding must retain its P3 severity and likelihood"]
    return []
