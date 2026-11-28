#!/usr/bin/env python3
"""Post Allure test metrics and report link to Jira Cloud via REST API v3."""

import base64
import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

ISSUE_KEY_RE = re.compile(r"\b([A-Z][A-Z0-9_]+-\d+)\b")


def extract_issue_keys() -> list[str]:
    sources = [
        os.environ.get("INPUT_JIRA_ISSUE", ""),
        os.environ.get("PR_TITLE", ""),
        os.environ.get("BRANCH_NAME", ""),
        os.environ.get("COMMIT_MESSAGE", ""),
    ]
    seen: list[str] = []
    for text in sources:
        for match in ISSUE_KEY_RE.findall(text or ""):
            if match not in seen:
                seen.append(match)
    if not seen:
        default_key = (os.environ.get("JIRA_DEFAULT_ISSUE") or "").strip()
        if default_key and ISSUE_KEY_RE.fullmatch(default_key):
            seen.append(default_key)
    return seen


def load_allure_summary(summary_path: Path) -> dict:
    if not summary_path.is_file():
        return {"total": 0, "passed": 0, "failed": 0, "broken": 0, "skipped": 0, "duration_s": 0.0}
    data = json.loads(summary_path.read_text(encoding="utf-8"))
    stat = data.get("statistic", {})
    time_info = data.get("time", {})
    return {
        "total": int(stat.get("total", 0)),
        "passed": int(stat.get("passed", 0)),
        "failed": int(stat.get("failed", 0)),
        "broken": int(stat.get("broken", 0)),
        "skipped": int(stat.get("skipped", 0)),
        "duration_s": round(int(time_info.get("duration", 0)) / 1000.0, 2),
    }


def jira_request(base_url: str, auth_header: str, method: str, path: str, payload: dict) -> tuple[int, str]:
    url = f"{base_url.rstrip('/')}{path}"
    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        method=method,
        headers={
            "Authorization": auth_header,
            "Accept": "application/json",
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return resp.status, resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8", errors="replace")


def build_adf_comment(stats: dict, report_url: str, run_url: str, branch: str, sha: str, pages_deployed: bool) -> dict:
    total = stats["total"]
    passed = stats["passed"]
    failed = stats["failed"]
    broken = stats["broken"]
    skipped = stats["skipped"]
    pass_rate = f"{(passed / total * 100):.1f}%" if total else "0.0%"
    gate_passed = total > 0 and failed == 0 and broken == 0
    status_label = "PASSED" if gate_passed else "FAILED (Quality Gate)"

    report_label = "Open Allure Report (GitHub Pages)" if pages_deployed else "Download Allure Report Artifact (PR Run)"

    def cell(text: str, bold: bool = False) -> dict:
        marks = [{"type": "strong"}] if bold else []
        node = {"type": "text", "text": str(text)}
        if marks:
            node["marks"] = marks
        return {"type": "tableCell", "content": [{"type": "paragraph", "content": [node]}]}

    def header_cell(text: str) -> dict:
        return {
            "type": "tableHeader",
            "content": [{"type": "paragraph", "content": [{"type": "text", "text": text, "marks": [{"type": "strong"}]}]}],
        }

    return {
        "body": {
            "type": "doc",
            "version": 1,
            "content": [
                {
                    "type": "heading",
                    "attrs": {"level": 3},
                    "content": [{"type": "text", "text": f"Automated QA & Security Test Report — {status_label}"}],
                },
                {
                    "type": "paragraph",
                    "content": [
                        {"type": "text", "text": "Branch: ", "marks": [{"type": "strong"}]},
                        {"type": "text", "text": f"{branch} ({sha[:7]})  |  "},
                        {"type": "text", "text": "Duration: ", "marks": [{"type": "strong"}]},
                        {"type": "text", "text": f"{stats['duration_s']}s"},
                    ],
                },
                {
                    "type": "table",
                    "attrs": {"isNumberColumnEnabled": False, "layout": "default"},
                    "content": [
                        {
                            "type": "tableRow",
                            "content": [
                                header_cell("Total"),
                                header_cell("Passed"),
                                header_cell("Failed"),
                                header_cell("Broken / Errors"),
                                header_cell("Skipped"),
                                header_cell("Pass Rate"),
                            ],
                        },
                        {
                            "type": "tableRow",
                            "content": [
                                cell(total, bold=True),
                                cell(passed),
                                cell(failed, bold=failed > 0),
                                cell(broken, bold=broken > 0),
                                cell(skipped),
                                cell(pass_rate, bold=True),
                            ],
                        },
                    ],
                },
                {
                    "type": "paragraph",
                    "content": [
                        {
                            "type": "text",
                            "text": report_label,
                            "marks": [{"type": "link", "attrs": {"href": report_url}}, {"type": "strong"}],
                        },
                        {"type": "text", "text": "   |   "},
                        {
                            "type": "text",
                            "text": "View GitHub Actions Run",
                            "marks": [{"type": "link", "attrs": {"href": run_url}}],
                        },
                    ],
                },
            ],
        }
    }


def main() -> int:
    base_url = (os.environ.get("JIRA_BASE_URL") or "").strip()
    email = (os.environ.get("JIRA_USER_EMAIL") or "").strip()
    token = (os.environ.get("JIRA_API_TOKEN") or "").strip()

    if not (base_url and email and token):
        print(
            "[Jira] Skipping Jira Cloud integration: set JIRA_BASE_URL, JIRA_USER_EMAIL, "
            "and JIRA_API_TOKEN in GitHub Secrets to enable automatic reporting."
        )
        return 0

    issue_keys = extract_issue_keys()
    if not issue_keys:
        print(
            "[Jira] No Jira issue key (e.g. QA-12) found in workflow input, PR title, branch name, "
            "commit message, or JIRA_DEFAULT_ISSUE. Skipping notification."
        )
        return 0

    summary_file = Path(os.environ.get("ALLURE_SUMMARY_PATH", "allure-report/widgets/summary.json"))
    stats = load_allure_summary(summary_file)

    repo = os.environ.get("GITHUB_REPOSITORY", "owner/repo")
    run_id = os.environ.get("GITHUB_RUN_ID", "0")
    server_url = os.environ.get("GITHUB_SERVER_URL", "https://github.com")
    run_url = f"{server_url}/{repo}/actions/runs/{run_id}"
    pages_url = os.environ.get("ALLURE_PAGES_URL", "").strip()
    pages_deployed = os.environ.get("PAGES_DEPLOYED", "false").lower() == "true"
    report_url = pages_url if (pages_deployed and pages_url) else run_url

    branch = os.environ.get("BRANCH_NAME", "main")
    sha = os.environ.get("GITHUB_SHA", "0000000")

    raw_creds = f"{email}:{token}".encode("utf-8")
    auth_header = "Basic " + base64.b64encode(raw_creds).decode("ascii")

    comment_payload = build_adf_comment(stats, report_url, run_url, branch, sha, pages_deployed)
    remote_link_payload = {
        "globalId": f"allure-report-{repo}",
        "application": {"type": "io.qameta.allure", "name": "Allure Reports (GitHub Actions)"},
        "relationship": "tested by",
        "object": {
            "url": report_url,
            "title": f"Allure Test Report ({repo})",
            "summary": f"Passed: {stats['passed']}/{stats['total']} | Failed: {stats['failed']} | Broken: {stats['broken']}",
            "icon": {
                "url16x16": "https://avatars.githubusercontent.com/u/5879127?s=16",
                "title": "Allure Report",
            },
        },
    }

    for key in issue_keys:
        link_status, link_resp = jira_request(
            base_url, auth_header, "POST", f"/rest/api/3/issue/{key}/remotelink", remote_link_payload
        )
        print(f"[Jira] {key} remote link -> HTTP {link_status}")
        if link_status >= 400:
            print(f"[Jira] Warning on remote link for {key}: {link_resp[:300]}")

        c_status, c_resp = jira_request(
            base_url, auth_header, "POST", f"/rest/api/3/issue/{key}/comment", comment_payload
        )
        print(f"[Jira] {key} comment -> HTTP {c_status}")
        if c_status >= 400:
            print(f"[Jira] Warning on comment for {key}: {c_resp[:300]}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
