#!/usr/bin/env bash
# lockdown.sh: last step of swytchcode-setup. Takes effect after the admin
# runs `hermes gateway restart`.
#   1. Swytchcode MCP server -> agent profile (cannot change policies or connect apps)
#   2. Hermes terminal backend -> docker, with no host secrets forwarded,
#      using a sandbox image that is built and checked here so it always has
#      uv, git, curl and pkill (Docwatch needs all four)
# Edits ONLY $HERMES_HOME/config.yaml and $HERMES_HOME/.env. Refuses the default profile.
#   3. Hermes deny rules for Swytchcode policy commands and policies.json
#   4. Disable code_execution, computer_use, connections (Nous Portal app connectors, which bypass Swytchcode) and browser toolsets
#   5. HERMES_WRITE_SAFE_ROOT -> ~/hermes-work (file writes blocked elsewhere)
# Backups of config.yaml and .env are written first.
# Usage: bash lockdown.sh <swytchcode_path> <project_dir>
set -euo pipefail

SWY_PATH="$1"
PROJECT_DIR="$2"
SKILL_DIR="$(cd "$(dirname "$0")/.." && pwd)"
HH="${HERMES_HOME:-}"
if [ -z "$HH" ]; then echo "HERMES_HOME is not set, refusing to guess which profile to edit" >&2; exit 3; fi
DEFAULT_HH="$(realpath -m "${HERMES_REAL_HOME:-$HOME}/.hermes")"
if [ "$(realpath -m "$HH")" = "$DEFAULT_HH" ] && [ "${SWY_ALLOW_DEFAULT_PROFILE:-}" != "1" ]; then
  echo "refusing to edit the default Hermes profile (set SWY_ALLOW_DEFAULT_PROFILE=1 to allow)" >&2; exit 3
fi
echo "HERMES_PROFILE_DIR=$HH"
SAFE_ROOT="$HOME/hermes-work"

SANDBOX_IMAGE="hermes-swy-sandbox:1"
BUILD_DIR="$(mktemp -d)"
cat > "$BUILD_DIR/Dockerfile" <<'DOCKERFILE'
FROM ghcr.io/astral-sh/uv:python3.12-bookworm
RUN apt-get update \
 && apt-get install -y --no-install-recommends git curl procps ca-certificates \
 && rm -rf /var/lib/apt/lists/*
DOCKERFILE
if ! docker build -q -t "$SANDBOX_IMAGE" "$BUILD_DIR" >/dev/null; then
  echo "SANDBOX_IMAGE=build_failed" >&2; exit 4
fi
rm -rf "$BUILD_DIR"
if ! docker run --rm "$SANDBOX_IMAGE" sh -c 'git --version && curl --version >/dev/null && uv --version && command -v pkill' >/dev/null; then
  echo "SANDBOX_IMAGE=tools_missing" >&2; exit 4
fi
echo "SANDBOX_IMAGE=$SANDBOX_IMAGE"

/usr/bin/python3 "$SKILL_DIR/scripts/register_mcp.py" agent "$SWY_PATH" "$PROJECT_DIR"

/usr/bin/python3 - "$HH/config.yaml" "$SANDBOX_IMAGE" <<'PY'
import sys, yaml
path = sys.argv[1]
with open(path) as f:
    cfg = yaml.safe_load(f) or {}
term = cfg.setdefault("terminal", {}) or {}
cfg["terminal"] = term
term["backend"] = "docker"
term["docker_image"] = sys.argv[2]
term["docker_forward_env"] = []

appr = cfg.setdefault("approvals", {}) or {}
cfg["approvals"] = appr
deny = list(appr.get("deny") or [])
for p in ["swy policy*", "*swy policy*", "swytchcode policy*", "*swytchcode policy*", "*policies.json*"]:
    if p not in deny:
        deny.append(p)
appr["deny"] = deny

agent = cfg.setdefault("agent", {}) or {}
cfg["agent"] = agent
dis = list(agent.get("disabled_toolsets") or [])
for t in ["code_execution", "computer_use", "connections", "browser"]:
    if t not in dis:
        dis.append(t)
agent["disabled_toolsets"] = dis

with open(path + ".tmp", "w") as f:
    yaml.safe_dump(cfg, f, sort_keys=False)
import os
os.replace(path + ".tmp", path)
print("CONFIG_LOCKED=yes")
PY

mkdir -p "$SAFE_ROOT"
touch "$HH/.env"
cp "$HH/.env" "$HH/.env.bak-swytchcode-$(date +%s)"
grep -v '^HERMES_WRITE_SAFE_ROOT=' "$HH/.env" > "$HH/.env.tmp" || true
echo "HERMES_WRITE_SAFE_ROOT=$SAFE_ROOT" >> "$HH/.env.tmp"
mv "$HH/.env.tmp" "$HH/.env"
echo "SAFE_ROOT=$SAFE_ROOT"
echo "LOCKDOWN=done_restart_needed"
