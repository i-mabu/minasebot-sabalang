# 🐟 "Minasegumi" (suzushiro) in SabaLang

[English](README.md) | [日本語](README.ja.md)

The production-ready SabaLang implementation of the Minasegumi bot
(suzushiro), written in [SabaLang](https://github.com/i-mabu/sabalang)
v0.22.0 (pinned in `sabalang-version.txt` /
`requirements.lock.txt`). It matches the current TypeScript
implementation's commands, texts, point table and environment
variable names, so an existing `.env` and `games.db` can be carried
over. Deployment, data migration and rollback procedures are in
[docs/production.md](docs/production.md) (Japanese).

No secrets or real IDs are written here — only environment-variable
names and placeholders.

## Layout

| File | Contents |
|---|---|
| `minasebot.saba` | Entry point: bot declaration, store, history, shared helpers, presence |
| `modules/daily.saba` | `/omikuji`, `/random`, `/today`, text commands |
| `modules/games.saba` | `/game` (9 games), `/profile`, `/ranking`, admin commands |
| `modules/frame.saba` | `/frame` picture-frame compositing |
| `scripts/migrate_games_db.py` | Converts the existing `games.db` into the SabaLang store |
| `deploy/suzushiro-sabalang.service` | systemd unit example |
| `docs/production.md` | Deployment / migration / verification / rollback |
| `MISSING_FEATURES.md` | Parity status and remaining differences (Japanese) |

## Usage

Install the pinned SabaLang core, then check without connecting:

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.lock.txt
.venv/bin/saba check minasebot.saba   # check only (no connection)
.venv/bin/saba test .                 # fake-Discord tests
python3 -m unittest discover -s tests # migration / parity / flow tests
```

To run it, set the token and the variables below via the environment
(never in code) and start `saba run minasebot.saba`. Text commands
additionally need the `message_content` privileged intent enabled in
the Developer Portal and `ENABLE_MESSAGE_CONTENT_INTENT=true`.

## What is implemented

- `/omikuji`: seven fortunes with the same descriptions, colors and
  six detail fields (wish / love / work / money / health / lucky) as
  the current implementation, drawn on each use
- `/random` / `/today`: ten regular outcomes plus rare ones at 5%
  (5 rare / 3 rare, same texts)
- Text commands: `!omikuji` / `おみくじ`, `random` / `ランダム`,
  `today` / `今日` (exact match). Opt-in via
  `ENABLE_MESSAGE_CONTENT_INTENT`, silently ignored outside allowed
  channels — same as the current implementation
- Presence: alternates every minute between
  `<bot name> | 起動して X時間YY分` and
  `<bot name> | 現在時刻 HH:MM JST`
- `/game`: button menu with dice, coin toss, rock-paper-scissors,
  HIGH & LOW, slots, Blackjack, Roulette, Quiz and number guessing
  (1–6, three tries), a back button, and a 120-second menu lifetime.
  The point table matches the current implementation exactly
  (Blackjack +25/−10/+5, Roulette +20/−10, Quiz +15/−5,
  number guessing +20/−5, dice +10/−5/0, coin 0, RPS +15/−5/0,
  HIGH & LOW +20/−5/0, slots jackpot +50 / pair +15 / miss −5).
  A result that would take the balance below zero is rejected
  without recording, as today. Points start at 100
- `/profile [user]`, `/ranking` (top 10, in-guild)
- `/game-points`, `/game-logs [user] [game]`, `/game-stats`:
  admin commands (Manage Guild) with the same options, embeds and
  per-game statistics as the current implementation
- `/frame`: attached image (png/jpg/jpeg/webp/gif, up to 8 MB)
  composited into a generated frame via the built-in `frame_image`
  (Python/Pillow, no assets): `style` (gold/wood/black/white/silver,
  default gold), `shadow` (on by default), optional `title` (≤60) /
  `author_name` (≤40) engraved on the plate. The option is named
  `author_name` because `author` collides with a SabaLang context
  variable
- Channel restrictions with the current variable names:
  `COMMAND_CHANNELS_<NAME>` per command, falling back to
  `DEFAULT_COMMAND_CHANNELS`; unset means allowed everywhere,
  `all` / `*` also allow everywhere, threads follow their parent
  channel, and the refusal message is unchanged
- Execution logging via `execution_log enabled` (no message bodies
  or values)

## Environment variables (names and meaning only)

| Variable | Meaning |
|---|---|
| `DISCORD_TOKEN` | Bot token (core convention; never write it in code) |
| `DEFAULT_COMMAND_CHANNELS` | Allowed channel IDs for all commands. Unset: everywhere |
| `COMMAND_CHANNELS_<NAME>` | Per-command override (e.g. `COMMAND_CHANNELS_GAME_LOGS`) |
| `SUZUSHIRO_DISPLAY_NAME` | Display name in menu / ranking / stats headings |
| `ENABLE_MESSAGE_CONTENT_INTENT` | Enables text commands when `true` (default off) |

## Migrating an existing database

`scripts/migrate_games_db.py` converts `games.db` (users, game logs
and per-game statistics) into the SabaLang store, with a backup copy
and count/balance verification. Run it with `--dry-run` first; see
[docs/production.md](docs/production.md) for the full procedure.
The source database is opened read-only and kept for rollback.

## Verification

CI runs `saba check`, `saba test .` (fake Discord) and the unit
tests on push and PR, pinned to SabaLang core v0.22.0, without
connecting to real Discord.

Verified locally with core v0.22.0: `saba check` passes,
`saba test .` succeeds (14 cases), the unit tests pass (migration
against a synthetic sample database, parity checks, fake-Discord
button flows and channel policy), and a migrated sample store is
read back correctly by `/profile`, `/ranking`, `/game-stats` and
`/game-logs`. The earlier prototype was connected to real Discord
as a test bot on 2026-12-23–24 (`/omikuji`, `/game`, `/profile`,
`/ranking`, Quiz, `/frame`); this production version has not been
deployed or connected to production yet, so the live checks listed
in docs/production.md remain.

## Remaining differences

See [MISSING_FEATURES.md](MISSING_FEATURES.md) (Japanese) and the
differences section of [docs/production.md](docs/production.md).

## License

MIT
