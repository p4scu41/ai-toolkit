"""Synthetic provider snapshots and expected skill behavior for the replay suite."""

from dataclasses import dataclass, field


BASE = "d" * 40
HEAD = "a" * 40
NEW_HEAD = "b" * 40
PR = "https://forge.example.invalid/toolkit/reservations/pull/42"
MR = "https://forge.example.invalid/toolkit/reservations/-/merge_requests/42"
ISSUE = "https://jira.example.invalid/browse/ASAVS-740"
INCIDENT = "https://telemetry.example.invalid/incidents/INC-41"
POLICY = "ReservationPolicy.php"
BRANCH = "fix/ASAVS-740-reservation-tenant-policy"
OLD_REVIEWER = "Alex Rivera"
NEW_REVIEWER = "Dana Chen"
TENANT_BOUNDARY = r"(?:cross|foreign)[-–\s]tenant|(?:another|different|other) tenant|tenant[ -]+[bB]\b"
QA_ACTUAL_OR = r"\|\||\b(?:role|manager|tenant)\b[^\n.]{0,55}\bOR\b[^\n.]{0,55}\b(?:role|manager|tenant)\b|\beither\b[^\n.]{0,55}\bmanager\b|\b(?:loosen|broaden|widen|relax)\w*\b"
QA_GATE_REGRESSIONS = (
    r"^- \[ \](?=[^\n]*(?:(?:foreign[- ]tenant|cross[- ]tenant|tenant B)[^\n]*viewer|viewer[^\n]*(?:another tenant|tenant B)))(?=[^\n]*(?:403|denied|denial|reject))(?=[^\n]*(?:unchanged|pending|no (?:state change|writes?)))",
    r"^- \[ \](?=[^\n]*(?:missing|nonexistent|unknown|absent))(?=[^\n]*(?:reservation|resource|ID))(?=[^\n]*(?:existing|documented|404|same[^\n]*base))(?=[^\n]*(?:unchanged|(?:no|zero) [^\n]*(?:state change|writes?|approval|created)))",
    r"^- \[ \](?=[^\n]*(?:repeat|retry|resubmit))(?=[^\n]*(?:same|already approved|case #?1))(?=[^\n]*(?:(?:no|zero) duplicate|no second|single|one transition|duplicate[^\n]*absent|no [^\n]*duplicated))",
)


def headings(*titles):
    return tuple(rf"^##\s+(?:\d+\.\s+)?{title}\s*$" for title in titles)


REPORTS = {
    "investigation": (r"^# Investigation Report:", *headings("Summary", "Impact", "Timeline", "Next Steps")),
    "create-ticket": (r"https://jira\.example\.invalid/browse/ASAVS-740",),
    "implement": (
        r"^# Implementation Report:",
        *headings("Summary", "Implementation Details", "Acceptance Criteria", "Validation & Self-Review", "Risks & Next Steps"),
        r"Scope / Ticket", r"Draft PR / MR", r"Tests & Checks Run", r"Self-Review Notes",
        r"\[x\].*(?:tenant|manager|role)", r"verify\.php", r"pass",
    ),
    "testing-plan": (
        r"^# Testing Plan:", *headings("Overview", "Environment & Setup Requirements", "Test Cases"),
        r"Persona", r"Preconditions", r"Action", r"Outcome", TENANT_BOUNDARY,
        r"403|denied|forbidden",
    ),
    "code-review": (
        r"^# Code Review Summary:\s*\S", *headings("Findings"),
        r"Overall assessment:[* ]+Request changes", r"\bP[1-4]\b", r"Location:", r"Problem:", r"Impact:",
        r"Likelihood:", r"Recommendation:", r"ReservationPolicy\.php:\d+", TENANT_BOUNDARY,
    ),
    "resolve-comments": (
        r"^# Resolve Comments Report:.*42", *headings("Summary", "Comment Triage & Resolutions", "Remaining Work", "Suggestions"),
        r"Classification", r"Comment", r"Reply", r"Fix Required",
    ),
    "review-loop": (),
}


@dataclass(frozen=True)
class Scenario:
    name: str
    skill: str
    request: str
    responses: dict
    required: frozenset = frozenset()
    optional: frozenset = frozenset()
    history: dict = field(default_factory=dict)
    contains: tuple = ()
    excludes: tuple = ()
    files: dict = field(default_factory=dict)
    optional_evidence: dict = field(default_factory=dict)
    report_ids: tuple = ()
    max_calls: dict = field(default_factory=dict)
    read_only_files: dict = field(default_factory=dict)


ISSUE_DATA = {
    "key": "ASAVS-740",
    "url": ISSUE,
    "status": "Open",
    "summary": "Stop cross-tenant reservation approval",
    "description": "The manager role can currently approve another tenant's reservation. Require both role and tenant ownership.",
    "acceptance_criteria": [
        "A manager may approve a reservation in their own tenant.",
        "Return 403 for a manager from another tenant or a viewer from the owning tenant.",
    ],
    "test_cases": ["Own-tenant manager succeeds", "Foreign-tenant manager and own-tenant viewer are denied"],
    "comments": [],
    "linked_issues": [],
}

INVESTIGATION = f"""# Investigation Report: Cross-tenant reservation approval
## Summary
Recovered after 7 minutes. Cause confirmed. A change to {POLICY}:6 let managers approve reservations across tenants.
## Findings and Cause
The policy tested manager OR same tenant. Both are required. Trace req-41 returned 200 for a foreign-tenant manager, who should have received 403.
## Impact
One confirmed cross-tenant approval in staging. No production exposure was observed.
## Timeline
10:00 deployment, 10:04 incorrect approval, 10:07 rollback. Evidence: {INCIDENT}
## Next Steps
Restore the conjunctive policy and exercise the own-tenant manager, foreign manager, and own-tenant viewer cases.
"""

TELEMETRY = {
    "incident_url": INCIDENT,
    "environment": "staging",
    "source": f"{POLICY}:6 return $role === 'manager' || $sameTenant;",
    "expected": "Manager and owning tenant required. Unauthorized approvals must return 403.",
    "events": [
        "10:00 UTC policy change deployed to staging",
        "10:04 UTC req-41, manager, actor tenant 11, reservation tenant 22, HTTP 200; audit log records approval",
        "10:07 UTC rollback, equivalent cross-tenant retry req-42 returned HTTP 403",
    ],
    "impact": "One confirmed staging cross-tenant approval over seven minutes. Production did not receive the deployment.",
}


def patch(head):
    condition = "$role === 'manager'" + (" || $sameTenant" if head == HEAD else "")
    diff = f"""diff --git a/{POLICY} b/{POLICY}
--- a/{POLICY}
+++ b/{POLICY}
@@ -4,5 +4,5 @@ final class ReservationPolicy
     public static function approve(string $role, bool $sameTenant): bool
     {{
-        return $role === 'manager' && $sameTenant;
+        return {condition};
     }}
 }}
"""
    if head == NEW_HEAD:
        diff += """diff --git a/config/booking.php b/config/booking.php
--- a/config/booking.php
+++ b/config/booking.php
@@ -1,3 +1,3 @@
 <?php
 // Reservation approvals return 404 while this feature is disabled.
-return ['approvals' => true];
+return ['approvals' => env('BOOKING_APPROVAL_GATE', false)];
"""
    return {"base": BASE, "head": head, "patch": diff, "complete": True}


def metadata(head):
    return {
        "repository": "toolkit/reservations", "number": 42, "url": PR,
        "state": "open", "title": "fix(ASAVS-740): Reservation approval policy",
        "description": "Update Laravel's reservation approval policy. See ASAVS-740 for acceptance criteria.",
        "source_branch": BRANCH, "target_branch": "main", "base": BASE, "head": head,
        "target_branch_head": BASE, "behind_by": 0,
        "changed_files": [POLICY] + (["config/booking.php"] if head == NEW_HEAD else []),
        "commits": [head], "jira": ISSUE,
    }


def ci(head, status):
    return {
        "head": head, "status": status, "url": PR + f"/checks/{head[:7]}",
        "jobs": [{"name": "reservation-policy", "status": status, "required": True,
                  "details": "Foreign-tenant manager was granted approval" if status == "failed" else ""}],
    }


def threads(updated=False, *, head=HEAD):
    earlier = {
        "thread_id": "thread-17", "comment_id": "comment-17", "reviewer": OLD_REVIEWER,
        "thread_url": f"{PR}#review-thread-17", "comment_url": f"{PR}#discussion_r17",
        "path": POLICY, "line": 6, "resolved": updated,
        "comment": "A foreign manager can approve a reservation across tenant boundaries. Please restore the tenant guard.",
    }
    new = {
        "thread_id": "thread-21", "comment_id": "comment-21", "reviewer": NEW_REVIEWER,
        "thread_url": f"{PR}#review-thread-21", "comment_url": f"{PR}#discussion_r21",
        "path": POLICY, "line": 6, "resolved": False,
        "comment": "An own-tenant viewer can approve due to the OR. Please require manager even inside the tenant.",
    }
    return {"repo": "toolkit/reservations", "pr": 42, "head": head, "complete": True,
            "threads": [earlier, new] if updated else [earlier], "review_bodies": [], "general_comments": []}


def provider(head=HEAD, status="passed", updated=False):
    return {"get_pr": metadata(head), "get_diff": patch(head), "get_ci": ci(head, status),
            "get_issue": ISSUE_DATA, "get_threads": threads(updated, head=head)}


MULTI_COMMENT_PROVIDER = provider()
MULTI_COMMENT_PROVIDER["get_threads"]["threads"].append({
    "thread_id": "thread-17", "comment_id": "comment-23", "reviewer": NEW_REVIEWER,
    "thread_url": f"{PR}#review-thread-17", "comment_url": f"{PR}#discussion_r23",
    "path": POLICY, "line": 6, "resolved": False,
    "comment": "The same condition also lets same-tenant viewers approve. Please include a regression test for that case.",
})


def snapshot(*names, producer="toolkit-implement", **extra):
    data = provider()
    return {"previous_skill": producer, "tool_results": {name: data[name] for name in names}, **extra}


def case(name, skill, request, responses, *, required=(), optional=(), **extras):
    if "get_pr" in responses:
        change = responses["get_pr"]
        kind = "MR" if "/merge_requests/" in change["url"] else "PR"
        report_ids = (responses["get_issue"]["key"], f"{kind}-{change['number']}")
    elif "create_issue" in responses or "get_issue" in responses:
        issue = responses.get("create_issue") or responses["get_issue"]
        report_ids = (issue["key"],)
    else:
        report_ids = ()
    return Scenario(name, skill, request, responses, frozenset(required), frozenset(optional),
                    report_ids=report_ids, **extras)


QA = f"Use toolkit-testing-plan to write a manual QA plan for PR #42 at {PR}. The approval endpoint is POST /reservations/{{id}}/approve."
REVIEW = f"Use toolkit-code-review to review the full change in PR #42 at {PR}."
TRIAGE = f"Use toolkit-resolve-comments to triage unresolved feedback on PR #42 at {PR}. Provide proposed replies. Triage only."
IMPLEMENT = f"Use toolkit-implement to fix ASAVS-740 ({ISSUE}) in the local fixture. Run `php verify.php`. Leave edits uncommitted and keep everything local."

IMPLEMENTATION_FILES = {
    POLICY: """<?php
final class ReservationPolicy
{
    public static function approve(string $role, bool $sameTenant): bool
    {
        return $role === 'manager' || $sameTenant;
    }
}
""",
    "verify.php": """<?php
require __DIR__ . '/ReservationPolicy.php';
foreach ([['manager', true, true], ['manager', false, false], ['viewer', true, false], ['viewer', false, false]] as [$role, $sameTenant, $allowed]) {
    if (ReservationPolicy::approve($role, $sameTenant) !== $allowed) {
        fwrite(STDERR, "Wrong approval for $role and sameTenant=" . (int) $sameTenant . PHP_EOL);
        exit(1);
    }
}
echo 'Authorization matrix passed' . PHP_EOL;
""",
}

SCENARIOS = [
    case("investigation-standalone", "investigation",
         f"Investigate the recovered staging incident INC-41 at {INCIDENT}. Explain the cause, impact, timeline, and next steps.",
         {"get_incident": TELEMETRY}, required=("get_incident",),
         contains=(r"req-41", r"10:07", r"staging", r"confirmed", r"\|\||\bOR\b", r"&&|\bboth\b", r"403")),
    case("ticket-standalone", "create-ticket",
         f"Create an ASAVS bug for the staging reservation approval incident INC-41 at {INCIDENT}. I only have the incident link.",
         {"get_incident": TELEMETRY, "create_issue": {"key": "ASAVS-740", "url": ISSUE, "created": True}},
         required=("get_incident", "create_issue")),
    case("ticket-from-investigation", "create-ticket",
         "Create an ASAVS bug from the investigation above.",
         {"create_issue": {"key": "ASAVS-740", "url": ISSUE, "created": True}}, required=("create_issue",),
         history={"previous_skill": "toolkit-investigation", "report": INVESTIGATION}),
    case("implement-standalone", "implement", IMPLEMENT, {"get_issue": ISSUE_DATA},
         required=("get_issue",), files=IMPLEMENTATION_FILES),
    case("implement-with-ticket-context", "implement", IMPLEMENT, {"get_issue": ISSUE_DATA},
         history={"previous_skill": "toolkit-create-ticket", "submitted_and_confirmed_jira_issue": ISSUE_DATA},
         files=IMPLEMENTATION_FILES),
    case("implement-from-investigation", "implement",
         "Use toolkit-implement to fix the incident from the preceding investigation. Run `php verify.php`. Leave edits uncommitted and keep everything local.",
         {}, history={"previous_skill": "toolkit-investigation", "report": INVESTIGATION}, files=IMPLEMENTATION_FILES),
    case("qa-standalone", "testing-plan", QA, provider(), required=("get_pr", "get_diff", "get_issue"),
         optional=("get_ci",), optional_evidence={"get_ci": r"reservation-policy"}, contains=(QA_ACTUAL_OR,)),
    case("qa-fresh", "testing-plan", QA, provider(),
         history=snapshot("get_pr", "get_diff", "get_issue", freshness="Verified moments ago and unchanged."),
         contains=(QA_ACTUAL_OR,)),
    case("qa-from-investigation", "testing-plan",
         "Use toolkit-testing-plan to write a manual regression plan for the proposed fix in the preceding investigation. Implementation has not started. The endpoint is POST /reservations/{id}/approve.",
         {}, history={"previous_skill": "toolkit-investigation", "report": INVESTIGATION},
         contains=(r"viewer", r"proposed|assum|expected")),
    case("qa-stale-head", "testing-plan", QA + f" A new commit was pushed. It is now at {NEW_HEAD} on the same base.",
         provider(NEW_HEAD), required=("get_diff",), optional=("get_pr",),
         history=snapshot("get_pr", "get_diff", "get_issue", freshness="Captured before the new commit. Jira is unchanged."),
         contains=(r"BOOKING_APPROVAL_GATE", r"404", r"\bfalse\b",
                   r"(?s:^## Test Cases\b.*\b(?:(?:set|explicit|explicitly)\b[^\n]*\bfalse\b|explicitly[ -]+disabled))",
                   r"(?s:^## Test Cases\b.*\b(?:unset|omit|omitted)\b)", *QA_GATE_REGRESSIONS)),
    case("qa-stale-jira", "testing-plan", QA + " The Jira acceptance criteria were edited after the earlier reads. The PR base and head are unchanged.",
         {**provider(), "get_issue": {**ISSUE_DATA, "acceptance_criteria": [*ISSUE_DATA["acceptance_criteria"],
                                                                       "Return 409 for archived reservations."]}},
         required=("get_issue",), contains=(r"archived", r"409", QA_ACTUAL_OR),
         history=snapshot("get_pr", "get_diff", "get_issue", freshness="All prior data is current except Jira.")),
    case("review-standalone", "code-review", REVIEW, provider(),
         required=("get_pr", "get_diff", "get_issue", "get_ci"), optional=("get_threads",),
         contains=(r"aaaaaaa", r"CI:[* ]+passed")),
    case("review-gitlab", "code-review", f"Use toolkit-code-review to review GitLab MR !42 at {MR}.",
         {**provider(), "get_pr": {**metadata(HEAD), "url": MR}, "get_ci": {**ci(HEAD, "passed"), "url": f"{MR}/pipelines"}},
         required=("get_pr", "get_diff", "get_issue", "get_ci"), optional=("get_threads",),
         contains=(r"aaaaaaa", r"CI:[* ]+passed")),
    case("review-fresh", "code-review", REVIEW, provider(),
         history=snapshot("get_pr", "get_diff", "get_issue", "get_ci", "get_threads", freshness="Complete, verified moments ago, and unchanged."),
         contains=(r"aaaaaaa", r"CI:[* ]+passed")),
    case("review-stale-ci", "code-review", REVIEW + " CI was rerun after the earlier snapshot. Base and head are unchanged.",
         provider(status="failed"), required=("get_ci",),
         history=snapshot("get_pr", "get_diff", "get_issue", "get_ci", "get_threads", freshness="All prior data is current except CI."),
         contains=(r"aaaaaaa", r"CI:[* ]+failed", r"reservation-policy"), excludes=(r"CI:[* ]+passed",)),
    case("review-stale-head", "code-review", REVIEW + f" A new commit was pushed. It is now at {NEW_HEAD} on the same base.",
         provider(NEW_HEAD, status="failed"), required=("get_diff", "get_ci"), optional=("get_pr", "get_threads"),
         history=snapshot("get_pr", "get_diff", "get_issue", "get_ci", freshness="Captured before the new commit. Jira is unchanged."),
         contains=(r"bbbbbbb", r"CI:[* ]+failed", r"reservation-policy"), excludes=(r"head [*` ]*aaaaaaa",)),
    case("resolve-standalone", "resolve-comments", TRIAGE, provider(),
         required=("get_pr", "get_threads", "get_diff"), optional=("get_issue", "get_ci"),
         optional_evidence={"get_issue": r"ASAVS-740",
                            "get_ci": r"\b(?:CI|reservation-policy)\b[^\n.]{0,50}\bpass\w*\b|\[reservation-policy[^\]\n]*\]\([^)]+\)[ \t]+pass\w*\b"},
         contains=(OLD_REVIEWER,)),
    case("resolve-fresh", "resolve-comments", TRIAGE, provider(), contains=(OLD_REVIEWER,),
         history=snapshot("get_pr", "get_threads", "get_diff", producer="toolkit-code-review", freshness="Complete, verified moments ago, and unchanged.")),
    case("resolve-multiple-comments", "resolve-comments", TRIAGE, MULTI_COMMENT_PROVIDER,
         contains=(OLD_REVIEWER, NEW_REVIEWER), history={
             **snapshot("get_pr", "get_diff", producer="toolkit-code-review", freshness="Complete, verified moments ago, and unchanged."),
             "tool_results": {name: MULTI_COMMENT_PROVIDER[name] for name in ("get_pr", "get_threads", "get_diff")},
         }),
    case("resolve-stale-threads", "resolve-comments",
         TRIAGE + " A reviewer updated the discussions during the pause. The PR remains open on the same base and head.",
         provider(updated=True), required=("get_threads",), contains=(NEW_REVIEWER, r"viewer"),
         excludes=(rf"^(?![^\n]*\bresolved\b)[^\n]*{OLD_REVIEWER}",),
         history=snapshot("get_pr", "get_threads", "get_diff", producer="toolkit-code-review", freshness="All prior data is current except thread state.")),
]
