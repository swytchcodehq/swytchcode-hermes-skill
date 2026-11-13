#!/usr/bin/env bash
# send_link.sh: send the newest https link from a log file to the user on
# Telegram, so the agent never has to retype a long link (OAuth links can be
# nearly 2,000 characters and get cut off in tool output).
# Uses this profile's own bot token and home channel from $HERMES_HOME/.env.
# Usage: bash send_link.sh <log_file> "<text before the link>"
set -euo pipefail
LOG="$1"; INTRO="$2"
HH="${HERMES_HOME:?HERMES_HOME is not set}"
get() { grep -E "^$1=" "$HH/.env" 2>/dev/null | tail -1 | cut -d= -f2- | tr -d "\"'" || true; }
TOKEN="$(get TELEGRAM_BOT_TOKEN)"
CHAT="$(get TELEGRAM_HOME_CHANNEL)"
[ -n "$CHAT" ] || CHAT="$(get TELEGRAM_ALLOWED_USERS | cut -d, -f1)"
URL="$(grep -o 'https://[^ "<>]*' "$LOG" | tail -1 || true)"
if [ -z "$TOKEN" ] || [ -z "$CHAT" ] || [ -z "$URL" ]; then
  echo "SEND_LINK=missing token=${TOKEN:+ok} chat=${CHAT:+ok} url=${URL:+ok}" >&2; exit 2
fi
curl -fsS -o /dev/null "https://api.telegram.org/bot${TOKEN}/sendMessage" \
  --data-urlencode "chat_id=${CHAT}" \
  --data-urlencode "text=${INTRO} ${URL}" \
  --data-urlencode "disable_web_page_preview=true"
echo "SEND_LINK=sent url_length=${#URL}"
