# 📌 games.db移行スクリプトのテスト（合成サンプルDBで検証します）
# 💡 実DBは使わず、現行版と同じ表定義のサンプルを作って変換します

import json
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "migrate_games_db.py"
GUILD_ID = "100000000000000001"


def make_sample_db(path):
    # 💡 現行版の表定義で、残高・戦績・履歴のあるサンプルを作ります
    conn = sqlite3.connect(path)
    conn.executescript(
        """
        CREATE TABLE users (
          user_id TEXT PRIMARY KEY,
          username TEXT NOT NULL DEFAULT '',
          points INTEGER NOT NULL DEFAULT 100,
          games INTEGER NOT NULL DEFAULT 0,
          wins INTEGER NOT NULL DEFAULT 0,
          losses INTEGER NOT NULL DEFAULT 0,
          created_at INTEGER NOT NULL DEFAULT (unixepoch()),
          updated_at INTEGER NOT NULL DEFAULT (unixepoch())
        );
        CREATE TABLE game_logs (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          user_id TEXT NOT NULL,
          username TEXT NOT NULL DEFAULT '',
          game TEXT NOT NULL,
          result TEXT NOT NULL,
          points_before INTEGER NOT NULL DEFAULT 0,
          points_change INTEGER NOT NULL DEFAULT 0,
          points_after INTEGER NOT NULL DEFAULT 0,
          created_at INTEGER NOT NULL DEFAULT (unixepoch()),
          metadata TEXT
        );
        """
    )
    conn.executemany(
        "INSERT INTO users (user_id, username, points, games, wins, losses)"
        " VALUES (?, ?, ?, ?, ?, ?)",
        [
            ("200000000000000001", "alice", 145, 3, 2, 1),
            ("200000000000000002", "bob", 90, 1, 0, 1),
            ("200000000000000003", "carol", 100, 0, 0, 0),
        ],
    )
    conn.executemany(
        "INSERT INTO game_logs (user_id, username, game, result,"
        " points_before, points_change, points_after, created_at, metadata)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        [
            ("200000000000000001", "alice", "blackjack", "win",
             100, 25, 125, 1767225600, '{"player": [11, 10]}'),
            ("200000000000000001", "alice", "roulette", "lose",
             125, -10, 115, 1767225660, '{"choice": "red", "number": 2}'),
            ("200000000000000001", "alice", "slots", "jackpot",
             115, 50, 165, 1767225720, None),
            ("200000000000000002", "bob", "quiz", "lose",
             100, -5, 95, 1767225780, None),
            ("200000000000000002", "bob", "system", "admin_adjustment",
             95, -5, 90, 1767225840,
             '{"reason": "調整", "executorId": "200000000000000009"}'),
        ],
    )
    conn.commit()
    conn.close()


class MigrateGamesDbTest(unittest.TestCase):
    def run_script(self, *extra):
        return subprocess.run(
            [sys.executable, str(SCRIPT),
             "--db", str(self.db), "--guild-id", GUILD_ID,
             "--store", str(self.store),
             "--backup-dir", str(self.backups), *extra],
            capture_output=True, text=True, check=False)

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.db = base / "games.db"
        self.store = base / "minasebot.store.db"
        self.backups = base / "backups"
        make_sample_db(self.db)

    def tearDown(self):
        self.tmp.cleanup()

    def test_dry_run_writes_nothing(self):
        result = self.run_script("--dry-run")
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["users"], 3)
        self.assertEqual(report["logs"], 5)
        self.assertEqual(report["points_total"], 335)
        self.assertFalse(self.store.exists())

    def test_migration_counts_balances_and_history(self):
        result = self.run_script()
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertTrue(all(report["checks"].values()))
        self.assertTrue(Path(report["source_backup"]).exists())

        conn = sqlite3.connect(self.store)
        try:
            self.assertEqual(
                conn.execute("PRAGMA integrity_check").fetchone()[0], "ok")
            points = dict(conn.execute(
                "SELECT scope_id, value FROM sabalang_store"
                " WHERE scope='member' AND field='points'"))
            self.assertEqual(
                json.loads(points[f"{GUILD_ID}:200000000000000001"]), 145)
            played = dict(conn.execute(
                "SELECT scope_id, value FROM sabalang_store"
                " WHERE scope='member' AND field='played'"))
            self.assertEqual(
                json.loads(played[f"{GUILD_ID}:200000000000000003"]), 0)
            history = conn.execute(
                "SELECT member_id, data FROM sabalang_history"
                " WHERE name='game_logs' AND guild_id=? ORDER BY id",
                (GUILD_ID,)).fetchall()
            self.assertEqual(len(history), 5)
            first = json.loads(history[0][1])
            self.assertEqual(first["game"], "blackjack")
            self.assertEqual(first["delta"], 25)
            self.assertEqual(first["legacy_id"], 1)
            stats = json.loads(conn.execute(
                "SELECT value FROM sabalang_store WHERE scope='global'"
                " AND field='game_stats'").fetchone()[0])
            self.assertEqual(stats["blackjack"]["wins"], 1)
            self.assertEqual(stats["slots"]["points"], 50)
            self.assertNotIn("system", stats)
        finally:
            conn.close()

    def test_rerun_requires_replace_history(self):
        self.assertEqual(self.run_script().returncode, 0)
        again = self.run_script()
        self.assertNotEqual(again.returncode, 0)
        replaced = self.run_script("--replace-history")
        self.assertEqual(replaced.returncode, 0, replaced.stderr)
        conn = sqlite3.connect(self.store)
        try:
            count = conn.execute(
                "SELECT COUNT(*) FROM sabalang_history"
                " WHERE name='game_logs' AND guild_id=?",
                (GUILD_ID,)).fetchone()[0]
            self.assertEqual(count, 5)
        finally:
            conn.close()


if __name__ == "__main__":
    unittest.main()
