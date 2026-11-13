#!/usr/bin/env bash
# preflight.sh: read-only checks before setup. Prints KEY=value lines.
# It never installs, writes or deletes anything.
# WSL note: Windows programs can show up on PATH through interop
# (/mnt/c/...). Those are never treated as installed here.
# Usage: bash preflight.sh <project_dir>

PROJECT_DIR="${1:-$HOME/agent-swy}"
SWY="$HOME/.local/bin/swytchcode"

linux_cmd() {  # prints ok if the command exists and is not a Windows path
  local p; p="$(command -v "$1" 2>/dev/null)"
  if [ -z "$p" ]; then echo missing; elif [[ "$p" == /mnt/* ]]; then echo windows_only; else echo ok; fi
}

echo "DOCKER_CLI=$(linux_cmd docker)"
if docker info >/dev/null 2>&1; then echo "DOCKER=ok"; else echo "DOCKER=missing"; fi
echo "CURL=$(linux_cmd curl)"
echo "PYTHON3=$(linux_cmd python3)"
if /usr/bin/python3 -c 'import yaml' >/dev/null 2>&1; then echo "PYYAML=ok"; else echo "PYYAML=missing"; fi
echo "HERMES=$(linux_cmd hermes)"

if [ -x "$SWY" ] && [ "$(head -c 4 "$SWY" | od -An -c | tr -d ' ')" = '177ELF' ]; then
  echo "SWYTCHCODE_LINUX=installed"
else
  echo "SWYTCHCODE_LINUX=not_installed"
fi
p="$(command -v swytchcode 2>/dev/null)"
if [[ "$p" == /mnt/* ]]; then echo "SWYTCHCODE_WINDOWS_ON_PATH=yes_ignored"; fi

if [ -d "$PROJECT_DIR/.swytchcode" ]; then echo "PROJECT=exists"; else echo "PROJECT=new"; fi
if [ -f "$HOME/.swytchcode/auth.json" ]; then echo "SWYTCHCODE_SESSION_FILE=yes"; else echo "SWYTCHCODE_SESSION_FILE=no"; fi
echo "HERMES_HOME_DIR=${HERMES_HOME:-unset}"
