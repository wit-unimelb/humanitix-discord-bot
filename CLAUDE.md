# Project: Humanitix Discord Bot

## What this project does
A Discord bot that interfaces with the Humanitix ticketing API. It lets Discord users query event info and manage ticket capacity.

## Key files
- `bot.py` — main bot file (message-based commands, to be replaced)
- `bot_reborn.py` — new bot file being built with slash commands
- `humanitix.py` — Humanitix API client class

## Current goal
Migrating from message-based commands (`on_message` + regex parsing) to **slash commands** using `discord.app_commands`. The user wants autocomplete on slash command arguments (e.g. event name suggestions).

## Bot commands to migrate
| Old message trigger | New slash command target |
|---|---|
| `list events` / `show events` | `/list_events` |
| `event details [name]` | `/event_details name:` |
| `ticket status for [name]` | `/ticket_status event:` |
| `update/set/change capacity for [name] to [n]` | `/update_capacity event: capacity:` |

## Tech stack
- Python 3.13
- discord.py 2.4+ (upgraded to fix `audioop` removal in Python 3.13)
- python-dotenv for secrets
- Virtual environment: `venv/`

## Setup
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## Key concepts learned this session
- `intents.message_content = True` is NOT needed for slash commands (only for reading message text)
- Slash commands use `@bot.tree.command()` and require syncing with `bot.tree.sync()`
- Autocomplete uses the `@app_commands.autocomplete()` decorator
- `audioop` was removed in Python 3.13 — fix: `pip install --upgrade discord.py`
- After upgrading packages, run `pip freeze > requirements.txt`

## Discord Developer Portal reminders
- Must enable privileged intents there if using `message_content`
- Slash commands need to be registered/synced to appear in Discord
