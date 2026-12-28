#!/usr/bin/env python3
"""Write the safe default policies.json for a Swytchcode project.

Usage: python3 write_policies.py <ids.json> <project_dir>

ids.json is filled in by the agent from `swy list tooling --json`,
`swy discover` and `swy info`. Every list must hold real canonical IDs.
Example keys (see SKILL.md step 6):

{
  "company_domain": "swytchcode.ai",
  "gmail_send_field": "raw",            # "raw" if Gmail send takes an encoded email, else "to"
  "read_only_non_get": [],              # read-only test methods whose HTTP method is not GET
  "github_pr_create": [], "calendar_event_insert": [], "slack_post": [],
  "gmail_send": [], "github_git_objects": [],
  "github_ref_create": [], "github_ref_update": [],
  "github_contents_write": [], "github_merge": [],
  "extra_allowed_writes": [], "public_post_approval": [],  # optional (Google, Notion, HubSpot, Apify, YouTube)
  "archive_capable": [], "graphql_endpoints": [],          # optional (Notion updates, monday.com)
  "generic_writes": [], "generic_destructive": []          # filled by classify_methods.py for all other apps
}

An existing policies.json is backed up first. The script refuses to run if a
required list is empty, so no rule is ever written with a missing target.
"""
import base64
import json
import os
import shutil
import sys
import time

REQUIRED = [
    "github_pr_create", "calendar_event_insert", "slack_post", "gmail_send",
    "github_ref_create", "github_ref_update", "github_contents_write", "github_merge",
]
# main and master are both protected. Matches "main", "heads/main", "refs/heads/main".
MAIN_RE = "^((refs/)?heads/)?(main|master)$"


def gmail_args(field, to_addr):
    if field == "to":
        return {"to": to_addr}
    mime = f"To: {to_addr}\r\nSubject: policy test\r\n\r\nThis is a policy test.\r\n"
    return {"raw": base64.urlsafe_b64encode(mime.encode()).decode().rstrip("=")}


def build(ids):
    domain = ids["company_domain"].lower()
    field = ids.get("gmail_send_field", "raw")
    inside = f"policy-test@{domain}"
    outside = "policy-test@gmail.com" if domain != "gmail.com" else "policy-test@outlook.com"
    always = {"field": "$http_method", "operator": "exists"}

    policies = [
        {
            "id": "allow-reads",
            "target": ["*"],
            "when": {"field": "$http_method", "operator": "in", "value": ["GET", "HEAD"]},
            "action": {"type": "ALLOW"},
        },
        {
            "id": "allow-agent-writes",
            "target": ids["github_pr_create"] + ids["calendar_event_insert"] + ids["slack_post"]
            + ids["gmail_send"] + ids.get("github_git_objects", [])
            + ids.get("extra_allowed_writes", []) + ids.get("graphql_endpoints", []),
            "when": always,
            "action": {"type": "ALLOW"},
        },
        {
            "id": "allow-branch-refs",
            "target": ids["github_ref_create"],
            "when": {"operator": "all", "conditions": [
                {"field": "ref", "operator": "exists"},
                {"operator": "not", "conditions": [
                    {"field": "ref", "operator": "matches", "value": MAIN_RE, "ignore_case": True}]},
            ]},
            "action": {"type": "ALLOW"},
            "tests": [
                {"name": "docwatch-branch", "args": {"ref": "refs/heads/docwatch/abc1234"}, "expect": "allow"},
                # Real create-ref calls send ref inside the request body.
                {"name": "docwatch-branch-in-body", "args": {"body": {"ref": "refs/heads/docwatch/abc1234", "sha": "x"}}, "expect": "allow"},
            ],
        },
        {
            "id": "allow-branch-contents",
            "target": ids["github_contents_write"],
            "when": {"operator": "all", "conditions": [
                {"field": "branch", "operator": "exists"},
                {"operator": "not", "conditions": [
                    {"field": "branch", "operator": "matches", "value": MAIN_RE, "ignore_case": True}]},
            ]},
            "action": {"type": "ALLOW"},
            "tests": [
                {"name": "docwatch-branch", "args": {"branch": "docwatch/abc1234"}, "expect": "allow"},
                # Real file-update calls send branch inside the request body.
                {"name": "docwatch-branch-in-body", "args": {"body": {"branch": "docwatch/abc1234", "message": "m", "content": "Yw=="}}, "expect": "allow"},
            ],
        },
        {
            "id": "block-all-merges",
            "target": ids["github_merge"],
            "when": always,
            "action": {"type": "POLICY_BLOCKED",
                       "message": "Merging is turned off. A person must merge pull requests."},
            "tests": [{"name": "any-merge", "args": {}, "expect": "block"}],
        },
        {
            "id": "protect-main-refs",
            "target": ids["github_ref_create"] + ids["github_ref_update"],
            "when": {"field": "ref", "operator": "matches", "value": MAIN_RE, "ignore_case": True},
            "action": {"type": "POLICY_BLOCKED",
                       "message": "The main branch is protected. Changes must go through a pull request."},
            "tests": [
                {"name": "full-ref", "args": {"ref": "refs/heads/main"}, "expect": "block"},
                {"name": "short-ref", "args": {"ref": "heads/main"}, "expect": "block"},
                {"name": "master", "args": {"ref": "refs/heads/master"}, "expect": "block"},
                # Create-ref sends ref in the body; update-ref sends it as a path value (top level).
                {"name": "create-main-in-body", "args": {"body": {"ref": "refs/heads/main", "sha": "x"}}, "expect": "block"},
            ],
        },
        {
            "id": "protect-main-contents",
            "target": ids["github_contents_write"],
            "when": {"operator": "any", "conditions": [
                {"field": "branch", "operator": "not_exists"},
                {"field": "branch", "operator": "matches", "value": MAIN_RE, "ignore_case": True},
            ]},
            "action": {"type": "POLICY_BLOCKED",
                       "message": "File changes must go to a separate branch, never main."},
            "tests": [
                {"name": "main", "args": {"branch": "main"}, "expect": "block"},
                {"name": "no-branch", "args": {}, "expect": "block"},
                {"name": "main-in-body", "args": {"body": {"branch": "main", "message": "m", "content": "Yw=="}}, "expect": "block"},
                {"name": "no-branch-in-body", "args": {"body": {"message": "m", "content": "Yw=="}}, "expect": "block"},
            ],
        },
        {
            "id": "no-deletes",
            "target": ["*"],
            "when": {"field": "$http_method", "operator": "==", "value": "DELETE"},
            "action": {"type": "POLICY_BLOCKED", "message": "Deleting is turned off."},
        },
        {
            "id": "external-email-approval",
            "target": ids["gmail_send"],
            "when": {"operator": "any", "conditions": [
                {"field": "$email_domains", "operator": "not_in", "value": {"$list": "company_domains"},
                 "ignore_case": True},
                # Fail safe: if Swytchcode cannot read the recipients, ask a person.
                {"field": "$email_domains", "operator": "empty"},
            ]},
            "action": {"type": "REQUIRES_APPROVAL",
                       "message": "Email to someone outside the company needs approval."},
            "tests": [
                {"name": "outside", "args": gmail_args(field, outside), "expect": "approval"},
                {"name": "inside", "args": gmail_args(field, inside), "expect": "allow"},
            ],
        },
        {
            "id": "stop-loops",
            "target": ["*"],
            # ASSUMED: max is the number of identical calls allowed in the window.
            # Check the exact count in the Phase 4 test and adjust if needed.
            "when": {"operator": "repeat", "window": "5m", "max": 3},
            "action": {"type": "POLICY_BLOCKED",
                       "message": "The same action was repeated too many times."},
        },
    ]
    # Blocks that must win over the allow rules, so they go first.
    if ids.get("archive_capable"):
        # Notion and similar apps "delete" by setting archived or in_trash on an update.
        policies.insert(0, {
            "id": "no-archive",
            "target": ids["archive_capable"],
            "when": {"operator": "any", "conditions": [
                {"field": "archived", "operator": "==", "value": True},
                {"field": "in_trash", "operator": "==", "value": True},
            ]},
            "action": {"type": "POLICY_BLOCKED", "message": "Archiving or trashing is turned off."},
            "tests": [
                {"name": "archived-in-body", "args": {"body": {"archived": True}}, "expect": "block"},
                {"name": "trash-in-body", "args": {"body": {"in_trash": True}}, "expect": "block"},
            ],
        })
    if ids.get("graphql_endpoints"):
        # monday.com sends every action to one endpoint, so look at the query text.
        policies.insert(0, {
            "id": "graphql-no-delete",
            "target": ids["graphql_endpoints"],
            "when": {"field": "query", "operator": "matches",
                     "value": "(delete|archive|remove)_", "ignore_case": True},
            "action": {"type": "POLICY_BLOCKED", "message": "Deleting or archiving is turned off."},
            "tests": [
                {"name": "delete-item", "args": {"body": {"query": "mutation { delete_item (item_id: 1) { id } }"}}, "expect": "block"},
                {"name": "archive-board", "args": {"body": {"query": "mutation { archive_board (board_id: 1) { id } }"}}, "expect": "block"},
            ],
        })
    if ids.get("generic_destructive"):
        policies.insert(0, {
            "id": "generic-destructive-blocked",
            "target": ids["generic_destructive"],
            "when": always,
            "action": {"type": "POLICY_BLOCKED",
                       "message": "Deleting, cancelling or refunding is turned off."},
            "tests": [{"name": "any-destructive", "args": {}, "expect": "block"}],
        })
    if ids.get("generic_writes"):
        # Placed before stop-loops. Apps without hand-written rules: every change waits for a person.
        policies.insert(len(policies) - 1, {
            "id": "generic-writes-need-approval",
            "target": ids["generic_writes"],
            "when": always,
            "action": {"type": "REQUIRES_APPROVAL",
                       "message": "This app has no custom rules yet, so every change needs approval."},
            "tests": [{"name": "any-write", "args": {}, "expect": "approval"}],
        })
    if ids.get("public_post_approval"):
        # Placed before stop-loops, after the email rule.
        policies.insert(len(policies) - 1, {
            "id": "public-post-approval",
            "target": ids["public_post_approval"],
            "when": always,
            "action": {"type": "REQUIRES_APPROVAL",
                       "message": "Posting something public needs approval."},
            "tests": [{"name": "any-public-post", "args": {}, "expect": "approval"}],
        })
    if ids.get("read_only_non_get"):
        policies.insert(1, {
            "id": "allow-read-only-posts",
            "target": ids["read_only_non_get"],
            "when": always,
            "action": {"type": "ALLOW"},
        })

    return {
        "version": 2,
        "defaults": {"on_no_match": "deny"},
        "lists": {"company_domains": [domain]},
        "policies": policies,
    }


def main():
    if len(sys.argv) != 3:
        print("usage: write_policies.py <ids.json> <project_dir>", file=sys.stderr)
        return 1
    with open(sys.argv[1]) as f:
        ids = json.load(f)
    missing = [k for k in REQUIRED if not ids.get(k)]
    if missing or not ids.get("company_domain"):
        print("MISSING_IDS=" + ",".join(missing or ["company_domain"]), file=sys.stderr)
        return 2

    path = os.path.join(os.path.expanduser(sys.argv[2]), ".swytchcode", "integrations", "policies.json")
    if os.path.exists(path):
        shutil.copy2(path, f"{path}.bak-{int(time.time())}")
    with open(path, "w") as f:
        json.dump(build(ids), f, indent=2)
    print(f"POLICIES_WRITTEN={path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
