# swytchcode-setup

A [Hermes Agent](https://github.com/NousResearch/hermes-agent) skill that connects an existing agent to [Swytchcode](https://swytchcode.com) with one message.

Send your bot `set up swytchcode` and it will:

1. Install the Swytchcode CLI and sign you in with a link
2. Create a project and connect GitHub, Slack, Gmail, Google Calendar and Google Drive, each through a link you tap (no API keys in chat)
3. Write safety policies that Swytchcode enforces on every call
4. Test each app with one harmless read
5. Lock the agent down (Docker sandbox, no access to its own policy file)
6. Reply with a short plain-English summary

![Setup summary](docs/screenshot.png)

## Default policies

| Rule | Effect |
|---|---|
| Default | Anything not allowed is denied |
| Reads | Allowed |
| Pull requests, calendar events, Slack posts | Allowed |
| Branches and commits | Allowed, except on main or master |
| Merges | Blocked |
| Deletes | Blocked |
| Email outside the company domain | Needs approval in Slack |
| Same action more than 3 times in 5 minutes | Blocked |

## Install

```bash
mkdir -p ~/.hermes/skills/productivity
cp -r swytchcode-setup ~/.hermes/skills/productivity/
```

Edit the Settings section at the top of `SKILL.md` (project folder, workspace, company domain), then send `/reload-skills` to your bot.

Test it on a separate Hermes profile first. The lockdown step refuses to run on the default profile.

## Requirements

- Linux or WSL2, with Docker
- Hermes Agent with a Telegram gateway
- A Swytchcode account. Slack approvals need a Business plan workspace.

## Notes

- Gmail has two send tools. Use the one whose endpoint ends in `/messages/send`. The other one only sends existing drafts.
- After an approval in Slack, Swytchcode runs the action in the background, usually within a few minutes. The agent should not call it again.
- To move a Slack connection to another workspace, disconnect it first, then connect again.

## License

MIT
