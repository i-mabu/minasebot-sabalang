# 🐟 "Minasegumi" prototype in SabaLang

[English](README.md) | [日本語](README.ja.md)

A prototype that explores how far the Minasegumi bot (minasebot /
suzushiro) can be written in [SabaLang](https://github.com/i-mabu/sabalang)
v0.22.0. It follows the language's channel restrictions, execution
logging, number formatting, block scope, session state and migration
support, generates picture frames without assets via `frame_image`,
and tracks the v0.22.0 live-connection hardening.

**This is not a production replacement.** The production Minasegumi
has not been touched. On 2026-12-23–24 it was connected to real
Discord as a test bot and `/omikuji`, `/game`, `/profile`,
`/ranking`, Quiz and `/frame` (including frame generation) were
verified working. Everything else (`/random`, `/today`, text
commands, the other games, admin commands, long-running presence
alternation) is verified only against the fake-Discord environment.
No secrets or real IDs are written here — only environment-variable
names and placeholders.

The Japanese README ([README.ja.md](README.ja.md)) carries the full
detail, including the store-migration procedure.

## Usage

You need the [SabaLang core](https://github.com/i-mabu/sabalang)
installed. Then, in this repository's folder:

```bash
saba check <file>.saba   # check only (no connection)
saba test .              # fake-Discord tests (no connection)
```

Live connection has only been done with a test bot; connecting to or
replacing production has not been done. For a live connection, set
the token etc. via environment variables as described in the core
README (never write values into code). The `message_content`
privileged intent used by text commands must also be enabled in the
Developer Portal.

## Files

| File | Contents |
|---|---|
| `minasebot.saba` | The prototype itself |
| `minasebot.test.json` | Expected strings for `saba test` |
| `MISSING_FEATURES.md` | Resolved items, remaining gaps, out-of-scope items and reasons (Japanese) |

## What is implemented

- `/omikuji`: seven fortunes (great blessing to great curse) as an
  embed, **fixed per day** via `today()` — the same result all day
  (shared with the text command)
- `/random` / `/today`: ten regular outcomes plus rare ones via
  `chance(0.05)`
- Text commands: `!omikuji` / `おみくじ`, `random` / `ランダム`,
  `today` / `今日` (exact match, shared functions with the slash
  commands). They respond only in channels allowed by
  `MINASEBOT_COMMAND_CHANNELS`; unset means no response (safe
  default)
- Presence: shows uptime at startup and alternates with the current
  time (JST) every minute via a schedule
- `/game`: a button menu (dice, coin toss, rock-paper-scissors,
  slots, HIGH & LOW, **Blackjack, number guessing, Quiz,
  Roulette**). A menu can be played once only; double clicks and
  stale menus never settle points twice. Points start at 100, and
  games with losses cannot be played below 5 points. The four
  extended games keep state in expiring session state; Blackjack
  shows the hand and total (face cards 10, ace 11→1)
- `/profile [user]`: points, plays, wins/losses, draws and **win
  rate**
- `/ranking`: top 10 via `top_members`, shown as mentions
- `/game-points`: admin point adjustment (integers only, reason
  recorded in history)
- `/game-logs [user]`: latest 20 history entries
- `/game-stats`: record count, participants, total plays (with
  overall win rate), total points
- `/frame`: takes an attached image (png/jpg/jpeg/webp, up to 10 MB)
  and replies with a generated frame (`frame_image`, no assets):
  `style` (gold/wood/black/white/silver, default gold), `shadow`
  (wall and shadow, on by default), optional `title` / `author_name`
  engraved on the bottom plate. Broken images and I/O failures come
  back as friendly Japanese guidance, not generic errors
- Channel restrictions: `/game`, `/profile`, `/ranking` only in
  `MINASEBOT_COMMAND_CHANNELS`, `/frame` only in
  `MINASEBOT_FRAME_CHANNELS`. **Unset means unusable everywhere**
  (safe default) — always set them to use these commands
- Execution logging: `execution_log enabled` in the bot declaration
  logs command start/finish/errors automatically (no message bodies
  or values)

## Environment variables (names and meaning only)

| Variable | Meaning |
|---|---|
| `DISCORD_TOKEN` | Bot token (core convention; never write it in code) |
| `MINASEBOT_COMMAND_CHANNELS` | Allowed channel IDs for `/game`, `/profile`, `/ranking` and text commands. Unset: slash commands unusable everywhere |
| `MINASEBOT_FRAME_CHANNELS` | Allowed channel IDs for `/frame`. Unset: unusable everywhere |

## Migrating an existing database

The prototype has not touched any real database. To carry over
existing points and records, use the core migration CLI
`saba import-store`: prepare intermediate JSON/CSV with member
`scope_id` in "guild ID:user ID" form, check with `--dry-run` first,
then import (existing values are skipped unless `--overwrite`).
History (`game_logs`) is outside `import-store`'s scope and needs a
separate conversion. See [README.ja.md](README.ja.md) for the full
procedure.

## Verification

CI (GitHub Actions) runs `saba check` on every `.saba` file and
`saba test .` on push and PR, pinned to SabaLang core v0.22.0,
without connecting to real Discord.

Checked with core v0.22.0: `saba check minasebot.saba` passes and
`saba test .` succeeds. The 2026-12-23–24 live test-bot connection
verified `/omikuji`, `/game`, `/profile`, `/ranking`, Quiz and
`/frame`; bugs found there were fixed in core v0.20.1–v0.20.4.
Not yet verified live: `/random`, `/today`, text commands, games
other than Quiz, admin commands, long-running presence alternation,
and all `/frame` style/shadow/plate combinations (these are covered
by fake-Discord tests). A broader fake-Discord sweep of all
commands, buttons and error cases was also done on 2026-12-23; see
[README.ja.md](README.ja.md) for details.

## Remaining gaps

The language-side gaps (P0–P2) are resolved. What remains is the
not-yet-verified live scope above and history migration. See
[MISSING_FEATURES.md](MISSING_FEATURES.md) (Japanese).

## License

MIT
