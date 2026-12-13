# Satrine-The Discord Moderation Bot

## What it does?
This bot is made for server moderators. It comes with custom commands and features to ensure systemic workflow.

## Commands
![alt text](img/commands.png)

## Feature
Preventing normal user using moderation commands.
![alt text](img/safety.png)

## How it was built
- It was built using python using **Py-cord** library.
- The database built with **SQLite** for python.

## War attack reminder
The GitHub Actions workflow in `.github/workflows/war-reminder.yml` runs every two hours (UTC) and can also be started manually. It runs a one-shot report script instead of keeping `bot.py` running.

Configure these GitHub repository settings under **Settings → Secrets and variables → Actions**:
- Add `BOT_TOKEN` as a repository secret.
- Add `COC_API_TOKEN` as a repository secret for the official current-war API.
- Add `WAR_CHANNEL_ID` as a repository variable.
- Add `CLAN_TAG` as a repository variable if you want to override the default clan tag.

The reminder currently supports regular clan wars, not Clan War League wars. The Clash of Clans API key must allow requests from the GitHub Actions runner's IP address. If the key is IP-restricted and the hosted runner's changing IPs are not allowed, use a self-hosted runner with a stable IP.

The workflow reads Discord user links from `database/database.db`. Commit that database file so the workflow can access the mappings. It contains Discord IDs and moderation data, so only commit it to a private repository if you accept storing that data in Git history. Update and commit it when the mappings change.

The workflow also runs `uv sync --frozen`, so commit both `pyproject.toml` and `uv.lock`.
GitHub-hosted runners are temporary and do not keep local database changes between runs.

## Syncing clan members
Run `uv run python -m coc_features.clan_info` to print the clan roster from ClashKing's cached clan profile. `CLAN_TAG` is optional and defaults to `2UQQJ088P`.

`COC_API_TOKEN` is used by the war reminder to fetch live war attacks from the official Clash of Clans API. Keep the token private. The `clan_roster` table is separate from `clan_members`, which stores the Discord user ID linked to a Clash of Clans member tag.



**Note:This project is made for educational purpose**

**Made by Renerfia**