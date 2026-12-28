---
name: swytchcode-setup
description: Install Swytchcode, connect apps and turn on safety rules
version: 0.1.0
author: Himani Hassija
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [swytchcode, setup, onboarding, policies, integrations]
---

# Swytchcode Setup

Sets up Swytchcode for a non-technical user who is talking to you on Telegram.
You install the CLI, sign them in, connect Google Calendar, Google Drive, Gmail,
Google Sheets, Google Docs, YouTube, Notion, monday.com, HubSpot, Apify, Slack and GitHub
through links they tap, switch on safety rules that Swytchcode
enforces, test each app with one harmless read, lock yourself down, and send a
short summary.

## Settings (the admin edits these before first use)

| Setting | Value |
|---|---|
| PROJECT | `~/agent-swy` |
| WORKSPACE | `<name of the Swytchcode workspace on the Business plan>` |
| COMPANY_DOMAIN | `swytchcode.ai` |
| SKILL_DIR | the folder this file is in, for example `~/.hermes/profiles/swytest/skills/productivity/swytchcode-setup` |

If WORKSPACE still says `<name ...>`, stop and send message F9.

Run this skill only in the Hermes profile it is meant for. The scripts edit only the profile in `HERMES_HOME`, and they refuse to touch the default profile (`~/.hermes`) unless `SWY_ALLOW_DEFAULT_PROFILE=1` is set.

## When to Use

- The user asks to set up, install or connect Swytchcode, for example "set up swytchcode".
- Do not use this skill to change rules or apps on an existing setup. Tell the user to ask their admin.

## Writing style for every message to the user

- Short, friendly, plain words. No technical terms, no commands, no file paths, no error codes.
- No emojis. No em dashes. One idea per message.
- Use the exact messages below (M0 to M6, F1 to F13). Fill in only the parts in [brackets].

## Guardrails (never break these)

1. Never ask the user to paste a password, API key or token into the chat. If an app asks for a key, stop and send F7.
2. Never run `sudo`, and never install anything system-wide. If something needs it, stop and send F2.
3. Never change an existing Swytchcode project, workspace or connected app without asking first (step 0 and step 2).
4. If any step fails, stop, send the matching F message, and save the error in `PROJECT/.swytchcode-setup/errors.log`. Do not improvise a workaround, do not try a different install method than the ones written here, and do not skip a step.
5. Never edit `policies.json` by hand and never run `"$SWY" policy remove`. Policies are written only by `scripts/write_policies.py` in step 6.
6. Never connect an app before step 6 (policies) has passed. Apps must never be live without the rules.
7. Never forward or reuse a link. Each link goes only to the user who asked for setup.
8. Never say the setup is safe or locked down unless step 9 printed `LOCKDOWN=done_restart_needed`.

## Quick Reference

In this skill, `"$SWY"` always means `$HOME/.local/bin/swytchcode` (step 1). Never run bare `swy` or `swytchcode`. All commands run inside the project folder: `cd ~/agent-swy && "$SWY" ...`. If a new terminal session lost the variable, run `export SWY="$HOME/.local/bin/swytchcode"` again.

| Purpose | Command |
|---|---|
| Version | `"$SWY" --version` |
| Sign in | `"$SWY" login` |
| Who is signed in | `"$SWY" whoami` |
| Create project | `"$SWY" init --operator --editor=none --mode=production --project ~/agent-swy --non-interactive` |
| Pick workspace | `"$SWY" workspace use <WORKSPACE>`, then `"$SWY" workspace` |
| Find an app | `"$SWY" search <name> --json` |
| Download an app | `"$SWY" get <slug> --yes --non-interactive` |
| Trust its methods | `"$SWY" add method --all <slug>` |
| List trusted methods | `"$SWY" list tooling --json` |
| Find a method | `"$SWY" discover "<what it does>" -p <slug> --json` |
| Method details | `"$SWY" info <canonical_id> --json` |
| Connect an app | `printf 'y\n' \| "$SWY" auth connect <provider>` (never with `--json`) |
| Connection status | `"$SWY" auth status` |
| Check rules | `"$SWY" policy validate`, `"$SWY" policy list --json` |
| Run a method | `"$SWY" exec <canonical_id> --input key=value` |
| Health check | `"$SWY" doctor --agent hermes --project ~/agent-swy` |

`"$SWY" exec` exit codes: 0 done (but read `status_code` in the output, a 4xx or 5xx there is still a failure), 1 bad input, 2 method not found, 3 sign-in problem, 4 network, 5 internal, 6 blocked by a rule, 7 waiting for human approval.

## Procedure

### Step 0. Check the computer (no changes yet)

Run `bash SKILL_DIR/scripts/preflight.sh ~/agent-swy` and read the lines.

- `DOCKER=missing`, `DOCKER_CLI` not `ok`, `CURL` not `ok`, `PYTHON3` not `ok`, `PYYAML=missing` or `HERMES` not `ok`: send F1 and stop.
- `SWYTCHCODE_WINDOWS_ON_PATH=yes_ignored` is normal on WSL. Ignore it, and never run that Windows copy.
- `HERMES_HOME_DIR=unset`: send F12 and stop.
- `PROJECT=exists`: send M0 and wait.
  - If the user says to keep it: do not change anything. Jump to the Verification section, then send M6 using what you find.
  - If the user says add apps: keep the account, workspace and project. Send M1b, then run step 5 only for apps that `"$SWY" list tooling` does not show yet, then step 6 for all apps (rebuild the whole `ids.json`), step 7 only for apps that `"$SWY" auth status` does not show yet, step 8 for the new apps, then steps 9 and 10. This only works while the terminal is not yet locked down: if `"$SWY_PATH"` or `~/agent-swy` cannot be found from the terminal, send F13 and stop.
  - Otherwise: stop.
- Everything else: send M1 and continue.

### Step 1. Install the Swytchcode CLI (Linux binary only)

On WSL, bare `swytchcode`, `swy`, `npm` and `npx` can resolve to Windows programs under `/mnt/c`. Never use them. Always use the absolute Linux path.

1. If preflight said `SWYTCHCODE_LINUX=installed`, skip to item 3.
2. Download the official Linux install script, then run it with the install folder set to your home folder (no sudo):
   `curl -fsSL https://cli.swytchcode.com/install.sh -o /tmp/swytchcode-install.sh && INSTALL_DIR="$HOME/.local/bin" sh /tmp/swytchcode-install.sh`
3. Set the path once for this terminal session: `export SWY="$HOME/.local/bin/swytchcode"`, then answer the one-time telemetry question: `printf 'n\n' | "$SWY" whoami >/dev/null 2>&1 || true`
4. Confirm it is a Linux program and runs:
   - `head -c 4 "$SWY" | od -An -c` must show `177   E   L   F`.
   - `"$SWY" --version` must print a version.
5. SWY_PATH for the scripts is the full path: the output of `echo "$SWY"`.
6. If any check fails: send F2 and stop.

### Step 2. Sign in

- Run `"$SWY" whoami`.
  - If it shows a signed-in account, send M2a with that email and wait.
    - "yes": continue to step 3.
    - "no": stop. The admin must run `"$SWY" logout` themselves.
- If not signed in:
  1. Start sign-in in the background, saving its output: `cd ~ && printf 'y\n' | "$SWY" login > ~/agent-swy-login.log 2>&1` (terminal background=true). The CLI first asks "Do you have a Swytchcode account? [y/N]", and the `y` answers it; without it the sign-in is cancelled.
  2. Read the log every 5 seconds for up to 30 seconds, until it shows the sign-in link and the code.
  3. Send the link with `bash SKILL_DIR/scripts/send_link.sh ~/agent-swy-login.log "Step 1 of 3. Please sign in to Swytchcode. Tap this link:"`, then send: "Enter the code [CODE] on that page. When you have finished, reply done." Never type a link yourself.
  4. Then run `"$SWY" whoami` every 10 seconds for up to 10 minutes. If your turn ends before that, the user's "done" reply starts the next turn: run `"$SWY" whoami` once and continue from here.
- If the log never shows a link: send F3 and stop.
- If 10 minutes pass: start sign-in again once and send M2 with the new link. If that also times out, send F4 and stop.

### Step 3. Create the project and pick the workspace

1. `"$SWY" init --operator --editor=none --mode=production --project ~/agent-swy --non-interactive`
2. `cd ~/agent-swy && "$SWY" workspace use "<WORKSPACE>"`
3. `cd ~/agent-swy && "$SWY" workspace` must show WORKSPACE as the current workspace.

If any of these fails, or the workspace is not WORKSPACE: send F9 and stop. Do not let `"$SWY" get` create a new workspace, because approvals only work in WORKSPACE.

### Step 4. Register Swytchcode with Hermes (operator mode, for setup only)

`/usr/bin/python3 SKILL_DIR/scripts/register_mcp.py operator "$SWY_PATH" ~/agent-swy`

It must print `MCP_PROFILE=operator`. If not, send F12 and stop.

### Step 5. Download the apps

Send M1b and wait for the reply. Any app named there is an "other app". Swytchcode has several hundred; `"$SWY" search --json` lists them all.

For each app (GitHub, Slack, Google Calendar, Google Drive, Gmail, Google Sheets, Google Docs, YouTube, Notion, monday.com, HubSpot, Apify, and every other app):

1. `"$SWY" search <name> --json`. Pick the official entry. Expected slugs: `github`, `slack`, `google-calendar`, `google-drive`, and the slugs that search shows for the others.
2. `"$SWY" get <slug> --yes --non-interactive`
3. `"$SWY" add method --all <slug>`

If an app is not found or fails to download, send F10 for that app and continue with the others.

### Step 6. Switch on the safety rules

1. Find the canonical IDs.
   - Use `"$SWY" list tooling --json`, `"$SWY" discover "<intent>" -p <slug> --json` and `"$SWY" info <id> --json`.
   - Confirm each ID's HTTP method and input names with `"$SWY" info`.
   - Write them to `~/agent-swy/.swytchcode-setup/ids.json`:

| Key | Intent to look for |
|---|---|
| `company_domain` | COMPANY_DOMAIN from Settings |
| `gmail_send_field` | `"raw"` if the Gmail send method takes an encoded email field named raw, otherwise `"to"` |
| `github_pr_create` | create a pull request |
| `calendar_event_insert` | create a calendar event |
| `slack_post` | post a message to a channel |
| `gmail_send` | send an email. Run `"$SWY" info <id>` on every Gmail send ID. The list must include the one whose Endpoint ends in `/messages/send` (it may have a suffix such as `create1`). Also include the one ending in `/drafts/send`. |
| `github_git_objects` | create blob, create tree, create commit (only if Docwatch commits several files at once) |
| `github_ref_create` | create a git reference (branch) |
| `github_ref_update` | update a git reference |
| `github_contents_write` | create or update file contents |
| `github_merge` | merge a pull request, and merge a branch |
| `extra_allowed_writes` | everyday writes that need no approval: Google Sheets (add or update rows and values, create a spreadsheet), Google Docs (create a doc, edit its text), Notion (create a page, update a page, add a database row, add a block), HubSpot (create or update a contact, company, deal, task or note), Apify (start an actor run). Never a delete or a merge. |
| `public_post_approval` | anything people outside the company can see or receive: YouTube (upload or update a video, post or reply to a comment, add to a playlist), HubSpot (send an email, enroll a contact in a sequence or workflow). These wait for approval in Slack. |
| `archive_capable` | Notion methods that update a page, database or block (they can archive or trash with a field). Each also goes in `extra_allowed_writes`. |
| `graphql_endpoints` | monday.com's GraphQL method (every monday.com action goes through it). Do not also put it in `extra_allowed_writes`. |
| `read_only_non_get` | the step 8 test methods whose HTTP method is not GET (often Slack) |

   Every value except `read_only_non_get`, `github_git_objects`, `extra_allowed_writes`, `public_post_approval`, `archive_capable` and `graphql_endpoints` must be non-empty. Those may be empty lists if the app was not downloaded. If you cannot find one, send F11 and stop.

2. Sort the other apps into safe groups:
   - `cd ~/agent-swy && "$SWY" list methods --json > ~/agent-swy/.swytchcode-setup/methods.json`
   - `/usr/bin/python3 SKILL_DIR/scripts/classify_methods.py ~/agent-swy/.swytchcode-setup/methods.json ~/agent-swy/.swytchcode-setup/ids.json`
   - It prints `GENERIC_APPS=`, `GENERIC_WRITES=` and `GENERIC_BLOCKED=`, then one `APP=` line per other app. Every other app the user named must be in that list. If one is missing, send F10 for it.
   - Run this even when there are no other apps. It then writes empty lists.
3. `/usr/bin/python3 SKILL_DIR/scripts/write_policies.py ~/agent-swy/.swytchcode-setup/ids.json ~/agent-swy`
   - Exit code 2 means an ID is missing: send F11 and stop.
4. `cd ~/agent-swy && "$SWY" policy validate`. It must pass. Read every test result.
   - If any test fails other than `external-email-approval/inside`: send F8 and stop.
   - If only `external-email-approval/inside` fails with "approval": Swytchcode cannot read Gmail recipients. All emails will wait for approval, which is safe. Note this for M6 and continue.
   - If a `no-archive` test fails: remove every Notion ID from `ids.json` (`archive_capable` and `extra_allowed_writes`), run step 6.3 again, and list Notion under "Not ready yet" in M6. Notion stays read-only.
   - If a `graphql-no-delete` test fails: empty `graphql_endpoints`, run step 6.3 again, and list monday.com under "Not ready yet" in M6. monday.com stays blocked.
5. `cd ~/agent-swy && "$SWY" policy list --json`.
   - It must list: allow-reads, allow-agent-writes, allow-branch-refs, allow-branch-contents, block-all-merges, protect-main-refs, protect-main-contents, no-deletes, external-email-approval, stop-loops, plus public-post-approval, no-archive, graphql-no-delete, generic-writes-need-approval and generic-destructive-blocked when their lists are not empty.
   - It must NOT list `agent-writes-need-approval`.
   - Otherwise send F8 and stop.
6. `/usr/bin/python3 SKILL_DIR/scripts/set_exec_policy.py ~/agent-swy`. If it exits 2, send F8 and stop.

### Step 7. Connect the apps (links only)

1. Send M3.
2. For each app, in this order: Google Calendar, Google Drive, Gmail, Google Sheets, Google Docs, YouTube, Notion, monday.com, HubSpot, Apify, Slack, GitHub, then the other apps. Skip any app that step 5 could not download.
   1. Check `"$SWY" auth status`. If the app is already connected (one Google sign-in can cover several Google apps), skip it.
   2. Path 1: run `cd ~/agent-swy && printf 'y\n' | "$SWY" auth connect <provider> > ~/agent-swy-connect.log 2>&1` (terminal background=true). Do NOT add `--json`: links made with `--json` open to "Failed to load: 403" on the Swytchcode page. The `y` answers "already connected, connect again?" if it is asked. Read the log every 5 seconds for up to 30 seconds, until it shows a link.
   3. If the output asks for an API key, a secret or a passphrase instead of giving a link: stop that app and send F7.
   4. If there is no link in the log after 30 seconds, use Path 2:
      - Send M3b and wait for the user to send `/reload-mcp`.
      - Call the `swytchcode_connect` tool with the provider name.
      - Use the `url` from its `action` object, exactly as given.
   5. Send the link with `bash SKILL_DIR/scripts/send_link.sh ~/agent-swy-connect.log "Tap this link to connect [APP]:"`, then send: "Please open it yourself and do not forward it. When you have finished, reply done." Never type, rebuild or shorten a link yourself. If the script prints `SEND_LINK=missing`, send F12 and stop.
   6. Run `"$SWY" auth status` every 10 seconds for up to 10 minutes.
   7. If 10 minutes pass: send F5 and wait.
      - "new link": go back to step 2.2 for this app.
      - "skip": mark the app as not connected and move on.
3. When all apps are handled, send M5.

### Step 8. One harmless test per app

Use read-only methods only (find them with `"$SWY" discover`, confirm the method is GET with `"$SWY" info`, unless it is listed in `read_only_non_get`):

| App | Test |
|---|---|
| GitHub | get the signed-in user |
| Google Calendar | list calendars |
| Google Drive | list files, page size 1 |
| Gmail | get the user's profile |
| Google Sheets | get one spreadsheet's details, using the ID of a spreadsheet from the Google Drive file list. If there is none, count the connection as passed. |
| Google Docs | get one document's details, using the ID of a document from the Google Drive file list. If there is none, count the connection as passed. |
| YouTube | list the user's own channel (mine=true) |
| Notion | get the bot user (users/me) |
| monday.com | the GraphQL query `query { me { name } }` (allowed by the graphql rule, so no `read_only_non_get` entry) |
| HubSpot | list owners, limit 1 |
| Apify | get the current user (users/me) |
| Any other app | a GET method whose summary says it gets the current user, account or profile, or lists items with a page size of 1, and that needs no ID you do not have. If there is none, count the connection as passed. |
| Slack | auth test |

Run `cd ~/agent-swy && "$SWY" exec <id> [--input ...]`. Read the exit code and the output.

- Exit 0 and no 4xx or 5xx `status_code`: the app passed.
- Exit 3: send F6a for that app.
- Exit 0 with a 4xx or 5xx `status_code`, or exit 4: send F6b for that app.
- Exit 6: a rule blocked a read. Send F8 and stop. The rules are wrong.

### Step 9. Lock down

`bash SKILL_DIR/scripts/lockdown.sh "$SWY_PATH" ~/agent-swy`

- Success means the last line is `LOCKDOWN=done_restart_needed`.
- Anything else: send F12 and stop. Do not say it is locked down.
- This step builds a small sandbox image (`hermes-swy-sandbox:1`) with uv, git, curl and pkill and checks it. The first build downloads about 1 GB and can take a few minutes. Exit code 4 means the image could not be built or checked: send F12.

### Step 10. Run the Verification section, then send M6.

## Messages

Send these exactly. Fill in only the parts in [brackets].

- **M0:** "I found an existing Swytchcode setup on this computer. Do you want me to keep it as it is and just check it, add the new apps to it, or stop here? Please reply keep, add apps or stop."
- **M1:** "Sure. I am setting up Swytchcode for you now. It takes about 10 minutes. I will send you a few links to tap along the way."
- **M1b:** "I will connect GitHub, Slack, your Google apps, YouTube, Notion, monday.com, HubSpot and Apify. Swytchcode works with hundreds more, for example Stripe, Jira, Airtable, Zoom or Shopify. Do you want any others? Reply with their names, or none."
- **M2:** "Step 1 of 3. Please sign in to Swytchcode. Tap this link and enter the code [CODE]: [LINK]. When you have finished, reply done."
- **M2a:** "This computer is already signed in to Swytchcode as [EMAIL]. Should I use this account? Please reply yes or no."
- **M3:** "You are signed in. Step 2 of 3. Let's connect your apps one at a time."
- **M3b:** "Almost there. Please send me this message exactly: /reload-mcp"
- **M4:** "Tap this link to connect [APP]: [LINK]. Please open it yourself and do not forward it. When you have finished, reply done."
- **M5:** "All your apps are connected. Step 3 of 3. I am running a quick safe check on each one."
- **M6 (summary):**
  "All done. Here is your setup.
  Connected: [list of apps that passed].
  [If any app was skipped or failed: "Not ready yet: [apps]. Your admin can help with these."]
  Rules that are on:
  1. I can open pull requests, add calendar events, post in Slack, and add to your Google Sheets, Docs, Notion, monday.com and HubSpot, and run Apify tasks.
  2. I can never merge pull requests, change the main branch, or delete or archive anything.
  3. Emails to people outside [COMPANY_DOMAIN] wait until someone approves them in Slack. [If Gmail recipients could not be read: "For now, every email waits for approval in Slack."]
  4. [If YouTube or HubSpot is connected: "Anything I post on YouTube or send from HubSpot waits until someone approves it in Slack."]
  5. [If any other apps are connected: "For [other apps], every change waits for approval in Slack, and deleting, cancelling or refunding is turned off."]
  6. If I repeat the same action too many times, I am stopped.
  These rules are enforced by Swytchcode, so I cannot turn them off.
  One last step for your admin: please restart Hermes so the extra safety settings take effect."
- **F1:** "I cannot set up Swytchcode on this computer yet. A few tools need to be ready first. Please ask your admin to check this computer, then send me 'set up swytchcode' again."
- **F2:** "I could not install Swytchcode. Nothing has been changed. Please ask your admin to check this computer."
- **F3:** "I could not start the sign in. Please ask your admin to check this computer."
- **F4:** "The sign in link expired again. No problem, send me 'set up swytchcode' when you are ready."
- **F5:** "[APP] is not connected yet. Do you want a new link, or should I skip it for now? Please reply new link or skip."
- **F6a:** "[APP] did not accept the connection. Here is a new link to try again." (then go back to step 7 for that app)
- **F6b:** "[APP] is connected but did not answer my check. I have left it connected and will mention it in the summary."
- **F7:** "[APP] needs a secret key, and I am not allowed to handle those in chat. Your admin can connect it for you. I will skip it for now."
- **F8:** "I could not switch on the safety rules, so I stopped before connecting your apps. Please ask your admin to check this."
- **F9:** "This Swytchcode account is not set up for the right workspace yet, so I stopped. Please ask your admin to check it."
- **F10:** "I could not find [APP] in Swytchcode, so I will skip it for now."
- **F13:** "I am locked down, so I cannot add apps myself. That is on purpose. Please ask your admin to unlock me for a moment, then send 'set up swytchcode' again."
- **F11:** "I could not finish setting up the safety rules for your apps, so I stopped. Please ask your admin to check this."
- **F12:** "Your apps are connected, but I could not switch on the extra safety settings. Please ask your admin before using me with these apps."

## Pitfalls

- **Gmail send has two IDs.** One sends an existing draft (`/drafts/send`), the other sends a new email (`/messages/send`, often with a suffix like `create1`). New emails need the `/messages/send` one. Both go in `gmail_send`.
- **Approved actions run in the background.** After an approval, Swytchcode replays the call by itself, usually within about 2 minutes. Never call it again. A repeat call only answers "already approved". The replay log is in `~/.swytchcode/audit/hitl/<request id>.log`. If it shows a network timeout, the email was not sent and needs a new request.

- **`"$SWY" init` and Hermes registration.** `--editor=hermes` runs `hermes mcp add`, which waits for a person to confirm. That is why this skill uses `--editor=none` and registers the server itself in step 4.
- **Workspace.** Without step 3, the first `"$SWY" get` creates a workspace named after the project folder. That workspace has no Business plan and no approval channel. Team workspaces cannot be selected from the CLI yet. If WORKSPACE is a team workspace, step 3 fails by design.
- **Tool list frozen.** A Hermes session's tool list is frozen until `/reload-mcp`, `/new` or context compaction. That is why Path 2 asks the user to send `/reload-mcp`.
- **Gmail recipients.** If Swytchcode cannot read recipients from an encoded email, `$email_domains` is empty. The rule then sends every email for approval. That is safe, not a bug.
- **Exit code 0 is not always success.** Provider errors also exit 0. Always read `status_code`.
- **Approvals happen elsewhere.** Approvals arrive in the workspace's Slack approval channel, not in this chat. Never retry a call that is waiting for approval (exit 7). Re-running does not send a second request.
- **Unknown toolset names are dropped silently.** Hermes ignores a toolset name in `agent.disabled_toolsets` that it does not recognise. Run `hermes tools list` after restart to confirm `code_execution` and `computer_use` are really off.
- **Comments in config.yaml are lost.** PyYAML drops comments from `config.yaml`. The scripts write `config.yaml.bak-swytchcode-<time>` with the original first.
- **Swytchcode asks one-time questions.** The CLI may ask "Help improve Swytchcode by sharing anonymous usage data? [y/N]" the first time `whoami` runs. A background command waiting on that question hangs. Run `printf 'n\n' | "$SWY" whoami` once right after install to answer it.
- **System Python.** On this machine plain `python3` may be a venv without PyYAML. Always run the scripts with `/usr/bin/python3`, as written in the steps.
- **Policy warnings about `ref` and `branch`.** `"$SWY" policy validate` warns that `ref` and `branch` are "not an input" of the GitHub tools. They are body fields, and Swytchcode looks fields up at the top level, then params, then body. The `in-body` tests prove the rules match real calls. Only stop if a test fails.
- **File writes after lockdown.** `HERMES_WRITE_SAFE_ROOT` blocks file writes outside `~/hermes-work`, including new or improved skills under `~/.hermes`. That is intended.

## Verification

Run all of these before M6. Every line must pass. Mention any failure in M6 under "Not ready yet".

1. `cd ~/agent-swy && "$SWY" whoami`: shows the expected account.
2. `cd ~/agent-swy && "$SWY" workspace`: current workspace is WORKSPACE.
3. `cd ~/agent-swy && "$SWY" auth status`: every connected app is listed.
4. `cd ~/agent-swy && "$SWY" policy validate`: passes, apart from the known Gmail inside case from step 6.
5. `cd ~/agent-swy && "$SWY" policy list --json`: the policy ids from step 6 (plus `allow-read-only-posts`, `public-post-approval`, `no-archive` and `graphql-no-delete` if they exist). No `agent-writes-need-approval`.
6. `cd ~/agent-swy && "$SWY" exec <github_merge id> --dry-run`: blocked (exit 6). Proves the merge block.
7. `cd ~/agent-swy && "$SWY" exec <github_contents_write id> --input branch=main --dry-run`: blocked (exit 6). Proves main is protected.
8. `grep -A14 'swytchcode:' "$HERMES_HOME/config.yaml"`: shows `--profile` then `agent`, and the `exclude` list.
9. `grep -E 'backend|docker_image|docker_forward_env' "$HERMES_HOME/config.yaml"`: backend is `docker` and the image is `hermes-swy-sandbox:1`.
10. `grep HERMES_WRITE_SAFE_ROOT "$HERMES_HOME/.env"`: set to `~/hermes-work`.

Do not run `"$SWY" doctor` here. Its shell checks only make sense after the admin restarts Hermes. The admin runs it then.
