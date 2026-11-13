#!/usr/bin/env python3
"""Register the Swytchcode MCP server in Hermes config.yaml.

Usage: python3 register_mcp.py <operator|agent> <swytchcode_path> <project_dir>

- operator: used during setup (has swytchcode_connect for app links).
- agent: used after lockdown (cannot add, change or remove policies).
In both cases swytchcode_add and swytchcode_policy_add are hidden from the
agent with Hermes tools.exclude.

A timestamped backup of config.yaml is written next to it first.
Note: PyYAML does not keep comments in config.yaml. The backup keeps them.
"""
import os
import shutil
import sys
import time

import yaml

EXCLUDE = ["swytchcode_add", "swytchcode_policy_add", "swytchcode_policy_remove", "swytchcode_init"]


def main():
    if len(sys.argv) != 4 or sys.argv[1] not in ("operator", "agent"):
        print("usage: register_mcp.py <operator|agent> <swytchcode_path> <project_dir>", file=sys.stderr)
        return 1
    profile, swy_path, project_dir = sys.argv[1], sys.argv[2], os.path.expanduser(sys.argv[3])
    if not os.path.isabs(swy_path) or not os.path.exists(swy_path):
        print(f"swytchcode binary not found at {swy_path}", file=sys.stderr)
        return 1

    hermes_home = os.environ.get("HERMES_HOME", "")
    if not hermes_home:
        print("HERMES_HOME is not set, refusing to guess which profile to edit", file=sys.stderr)
        return 3
    default_home = os.path.realpath(os.path.expanduser(os.environ.get("HERMES_REAL_HOME", "~") + "/.hermes"))
    if os.path.realpath(hermes_home) == default_home and os.environ.get("SWY_ALLOW_DEFAULT_PROFILE") != "1":
        print("refusing to edit the default Hermes profile (set SWY_ALLOW_DEFAULT_PROFILE=1 to allow)", file=sys.stderr)
        return 3
    cfg_path = os.path.join(hermes_home, "config.yaml")
    if not os.path.exists(cfg_path):
        print(f"Hermes config not found at {cfg_path}", file=sys.stderr)
        return 1

    shutil.copy2(cfg_path, f"{cfg_path}.bak-swytchcode-{int(time.time())}")
    with open(cfg_path) as f:
        cfg = yaml.safe_load(f) or {}

    servers = cfg.setdefault("mcp_servers", {}) or {}
    cfg["mcp_servers"] = servers
    servers["swytchcode"] = {
        "command": swy_path,
        "args": ["mcp", "serve", "--profile", profile, "--project", project_dir],
        "enabled": True,
        # Same HOME the setup used, so the MCP server finds this Swytchcode session.
        "env": {"HOME": os.path.expanduser("~")},
        "tools": {"exclude": EXCLUDE},
    }

    tmp = cfg_path + ".tmp"
    with open(tmp, "w") as f:
        yaml.safe_dump(cfg, f, sort_keys=False)
    os.replace(tmp, cfg_path)
    print(f"HERMES_PROFILE_DIR={hermes_home}")
    print(f"MCP_PROFILE={profile}")
    print(f"MCP_EXCLUDED={','.join(EXCLUDE)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
