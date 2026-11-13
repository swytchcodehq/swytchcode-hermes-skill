#!/usr/bin/env python3
"""Set retry and idempotency settings per integration in manifest.json.

Usage: python3 set_exec_policy.py <project_dir>

- gmail, slack: max_retries 0, so Swytchcode never resends a message by itself
  (these APIs have no idempotency key, so a retry could send it twice).
- github: idempotency mode "dynamic".

Only integration entries whose key contains one of those names are touched.
Prints each change. Exits 2 if no matching entry is found, so the agent stops.
A backup of manifest.json is written first.
"""
import json
import os
import shutil
import sys
import time

RULES = {
    "gmail": {"max_retries": 0},
    "slack": {"max_retries": 0},
    "github": {"idempotency": {"mode": "dynamic", "header_name": "Idempotency-Key"}},
}


def walk(node, changes):
    if not isinstance(node, dict):
        return
    for key, val in node.items():
        if isinstance(val, dict) and ("version" in val or "methods" in val):
            for name, settings in RULES.items():
                if name in key.lower():
                    ep = val.setdefault("execution_policy", {})
                    ep.update(settings)
                    changes.append(f"{key}: {json.dumps(settings)}")
        walk(val, changes)


def main():
    if len(sys.argv) != 2:
        print("usage: set_exec_policy.py <project_dir>", file=sys.stderr)
        return 1
    path = os.path.join(os.path.expanduser(sys.argv[1]), ".swytchcode", "integrations", "manifest.json")
    with open(path) as f:
        manifest = json.load(f)
    changes = []
    walk(manifest, changes)
    if not changes:
        print("NO_MATCHING_ENTRIES", file=sys.stderr)
        return 2
    shutil.copy2(path, f"{path}.bak-{int(time.time())}")
    with open(path, "w") as f:
        json.dump(manifest, f, indent=2)
    for c in changes:
        print("CHANGED " + c)
    return 0


if __name__ == "__main__":
    sys.exit(main())
