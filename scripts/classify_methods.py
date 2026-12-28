#!/usr/bin/env python3
"""Sort the methods of every "other" app into safety groups.

Usage:
  classify_methods.py <methods.json> <ids.json>

methods.json is the output of `swy list methods --json` (an object with a
"methods" list, each with canonical_id, integration, http_method, summary).

The apps that already have hand-written rules (their IDs are in ids.json)
are left alone. Every other app gets two safe groups, written back into
ids.json:

  generic_destructive  writes whose name or summary looks like deleting,
                       trashing, archiving, cancelling, refunding and so on.
                       These are blocked.
  generic_writes       every other non-GET method. These wait for approval.

GET methods are reads and are already allowed by the allow-reads rule.
DELETE methods are already blocked by the no-deletes rule.
"""
import json
import re
import sys

LIST_KEYS = [
    "github_pr_create", "calendar_event_insert", "slack_post", "gmail_send",
    "github_git_objects", "github_ref_create", "github_ref_update",
    "github_contents_write", "github_merge", "read_only_non_get",
    "extra_allowed_writes", "public_post_approval", "archive_capable",
    "graphql_endpoints",
]

DESTRUCTIVE = re.compile(
    r"delete|trash|remove|archive|purge|obliterate|destroy|erase|wipe|"
    r"revoke|cancel|refund|void|terminate|disable|deactivate|unsubscribe|"
    r"truncate|uninstall|unlink|unpublish",
    re.IGNORECASE,
)


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(2)
    methods_path, ids_path = sys.argv[1], sys.argv[2]
    data = json.load(open(methods_path))
    methods = data.get("methods", data) if isinstance(data, dict) else data
    ids = json.load(open(ids_path))

    by_id = {m["canonical_id"]: m for m in methods if m.get("canonical_id")}
    curated_ids = {i for k in LIST_KEYS for i in ids.get(k, []) or []}
    curated_apps = {by_id[i].get("integration") for i in curated_ids if i in by_id}

    destructive, writes, apps = [], [], set()
    for m in methods:
        app = m.get("integration")
        if not app or app in curated_apps:
            continue
        verb = (m.get("http_method") or "").upper()
        if verb in ("GET", "HEAD", "OPTIONS", "DELETE"):
            continue
        apps.add(app)
        # Skip the app prefix, so an app named like an action (Close CRM) is not matched.
        action = m.get("canonical_id", "").split(".", 1)[-1]
        text = action + " " + (m.get("summary") or "")
        (destructive if DESTRUCTIVE.search(text) else writes).append(m["canonical_id"])

    ids["generic_destructive"] = sorted(destructive)
    ids["generic_writes"] = sorted(writes)
    json.dump(ids, open(ids_path, "w"), indent=2)
    print(f"GENERIC_APPS={len(apps)} GENERIC_WRITES={len(writes)} GENERIC_BLOCKED={len(destructive)}")
    for a in sorted(apps):
        print(f"APP={a}")


if __name__ == "__main__":
    main()
