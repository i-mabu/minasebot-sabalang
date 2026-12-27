#!/usr/bin/env python3
# 📌 games.dbからSabaLang storeへの移行スクリプト
# 💡 現行TypeScript版のgames.db（users / game_logs）を読み取り専用で開き、
# 💡 SabaLangのstore DB（sabalang_store / sabalang_history）へ変換します。
# 💡 ポイント・戦績・履歴・ゲーム別集計を移し、件数と残高合計を照合します。
# 💡 実DBの値は表示しません（件数と合計だけを報告します）

import argparse
import json
import shutil
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

# 💡 store側の表定義はSabaLang本体v0.22.0のSqliteStoreと一致させます
STORE_TABLES = [
    "CREATE TABLE IF NOT EXISTS sabalang_store ("
    "scope TEXT NOT NULL, scope_id TEXT NOT NULL, "
    "field TEXT NOT NULL, value TEXT NOT NULL, "
    "updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, "
    "PRIMARY KEY (scope, scope_id, field))",
    "CREATE TABLE IF NOT EXISTS sabalang_history ("
    "id INTEGER PRIMARY KEY AUTOINCREMENT, "
    "name TEXT NOT NULL, guild_id TEXT NOT NULL, "
    "member_id TEXT NOT NULL, data TEXT NOT NULL, "
    "created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)",
    "CREATE INDEX IF NOT EXISTS sabalang_history_lookup "
    "ON sabalang_history (name, guild_id, member_id, id)",
]

GAME_NAMES = [
    "blackjack", "roulette", "quiz", "numberguess",
    "dice", "coin", "rps", "highlow", "slots",
]


def integrity_ok(conn):
    # 💡 SQLiteの整合性チェック結果がokかどうかを返します
    row = conn.execute("PRAGMA integrity_check").fetchone()
    return bool(row) and row[0] == "ok"


def read_source(db_path):
    # 💡 移行元は読み取り専用で開き、表と列の存在を確かめます
    uri = f"file:{Path(db_path).resolve()}?mode=ro"
    conn = sqlite3.connect(uri, uri=True)
    conn.row_factory = sqlite3.Row
    try:
        if not integrity_ok(conn):
            raise ValueError("移行元DBの整合性チェックに失敗しました")
        tables = {
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'")
        }
        for table in ("users", "game_logs"):
            if table not in tables:
                raise ValueError(f"移行元DBに {table} 表がありません")
        users = [dict(row) for row in conn.execute(
            "SELECT user_id, username, points, games, wins, losses "
            "FROM users ORDER BY user_id")]
        logs = [dict(row) for row in conn.execute(
            "SELECT id, user_id, username, game, result, points_before, "
            "points_change, points_after, created_at, metadata "
            "FROM game_logs ORDER BY id")]
    finally:
        conn.close()
    return users, logs


def build_plan(users, logs, guild_id):
    # 💡 変換内容（store行・履歴行・集計）を組み立てます
    played_users = {
        log["user_id"] for log in logs if log["game"] != "system"
    }
    store_rows = []
    for user in users:
        scope_id = f"{guild_id}:{user['user_id']}"
        fields = {
            "points": user["points"],
            "plays": user["games"],
            "wins": user["wins"],
            "losses": user["losses"],
            "played": 1 if user["user_id"] in played_users else 0,
        }
        for field, value in fields.items():
            store_rows.append(("member", scope_id, field, value))

    stats = {}
    for log in logs:
        if log["game"] == "system":
            continue
        row = stats.setdefault(log["game"], {
            "games": 0, "wins": 0, "losses": 0, "draws": 0, "points": 0,
        })
        row["games"] += 1
        if log["result"] in ("win", "jackpot"):
            row["wins"] += 1
        elif log["result"] == "lose":
            row["losses"] += 1
        elif log["result"] == "draw":
            row["draws"] += 1
        row["points"] += log["points_change"]
    store_rows.append(("global", "global", "game_stats", stats))

    history_rows = []
    for log in logs:
        metadata = log["metadata"]
        if isinstance(metadata, str) and metadata:
            try:
                metadata = json.loads(metadata)
            except ValueError:
                pass
        data = {
            "game": log["game"],
            "result": log["result"],
            "delta": log["points_change"],
            "points_before": log["points_before"],
            "points_after": log["points_after"],
            "username": log["username"],
            "metadata": metadata,
            "legacy_id": log["id"],
            "legacy_created_at": log["created_at"],
        }
        created_at = datetime.fromtimestamp(
            log["created_at"] or 0, tz=timezone.utc).isoformat()
        history_rows.append(
            ("game_logs", guild_id, log["user_id"], data, created_at))

    report = {
        "users": len(users),
        "logs": len(logs),
        "points_total": sum(user["points"] for user in users),
        "points_change_total": sum(
            log["points_change"] for log in logs),
        "played_users": len(played_users),
        "game_stats": stats,
    }
    return store_rows, history_rows, report


def backup_file(path, backup_dir, label):
    # 💡 上書き前に退避コピーを作ります（WAL等の付随ファイルも含めます）
    path = Path(path)
    if not path.exists():
        return None
    backup_dir = Path(backup_dir)
    backup_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    destination = backup_dir / f"{label}-{stamp}{path.suffix}"
    shutil.copy2(path, destination)
    for suffix in ("-wal", "-shm"):
        sidecar = Path(str(path) + suffix)
        if sidecar.exists():
            shutil.copy2(sidecar, Path(str(destination) + suffix))
    return str(destination)


def write_store(store_path, store_rows, history_rows, guild_id,
                replace_history):
    # 💡 1つの取引で書き込み、既存履歴がある場合は明示指定なしに止めます
    conn = sqlite3.connect(store_path)
    try:
        for statement in STORE_TABLES:
            conn.execute(statement)
        existing = conn.execute(
            "SELECT COUNT(*) FROM sabalang_history "
            "WHERE name='game_logs' AND guild_id=?",
            (guild_id,)).fetchone()[0]
        if existing and not replace_history:
            raise ValueError(
                "移行先に同じギルドの履歴が既にあります。"
                "置き換える場合は --replace-history を付けてください"
                f"（既存 {existing} 件）")
        with conn:
            if existing:
                conn.execute(
                    "DELETE FROM sabalang_history "
                    "WHERE name='game_logs' AND guild_id=?",
                    (guild_id,))
            for scope, scope_id, field, value in store_rows:
                conn.execute(
                    "INSERT INTO sabalang_store "
                    "(scope, scope_id, field, value) VALUES (?, ?, ?, ?) "
                    "ON CONFLICT(scope, scope_id, field) "
                    "DO UPDATE SET value=excluded.value, "
                    "updated_at=CURRENT_TIMESTAMP",
                    (scope, scope_id, field,
                     json.dumps(value, ensure_ascii=False)))
            for name, gid, member_id, data, created_at in history_rows:
                conn.execute(
                    "INSERT INTO sabalang_history "
                    "(name, guild_id, member_id, data, created_at) "
                    "VALUES (?, ?, ?, ?, ?)",
                    (name, gid, member_id,
                     json.dumps(data, ensure_ascii=False), created_at))
        if not integrity_ok(conn):
            raise ValueError("移行先DBの整合性チェックに失敗しました")
    finally:
        conn.close()


def verify_store(store_path, guild_id, report):
    # 💡 移行先の件数・残高合計・履歴件数を移行元と照合します
    uri = f"file:{Path(store_path).resolve()}?mode=ro"
    conn = sqlite3.connect(uri, uri=True)
    try:
        prefix = f"{guild_id}:"
        rows = conn.execute(
            "SELECT scope_id, value FROM sabalang_store "
            "WHERE scope='member' AND field='points'").fetchall()
        member_rows = [row for row in rows if row[0].startswith(prefix)]
        points_total = sum(json.loads(row[1]) for row in member_rows)
        history_count = conn.execute(
            "SELECT COUNT(*) FROM sabalang_history "
            "WHERE name='game_logs' AND guild_id=?",
            (guild_id,)).fetchone()[0]
        stats_row = conn.execute(
            "SELECT value FROM sabalang_store WHERE scope='global' "
            "AND scope_id='global' AND field='game_stats'").fetchone()
        stats = json.loads(stats_row[0]) if stats_row else {}
    finally:
        conn.close()
    checks = {
        "users_match": len(member_rows) == report["users"],
        "points_total_match": points_total == report["points_total"],
        "logs_match": history_count == report["logs"],
        "game_stats_match": stats == report["game_stats"],
    }
    if not all(checks.values()):
        raise ValueError(f"移行後の照合に失敗しました: {checks}")
    return checks


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="games.dbをSabaLang store DBへ変換します")
    parser.add_argument("--db", required=True, help="移行元games.db")
    parser.add_argument(
        "--guild-id", required=True,
        help="対象ギルドID（users表にギルド情報が無いため必須）")
    parser.add_argument(
        "--store", default="minasebot.store.db",
        help="移行先store DB（既定: minasebot.store.db）")
    parser.add_argument(
        "--backup-dir", default="backups",
        help="退避コピーの置き場所（既定: backups）")
    parser.add_argument(
        "--replace-history", action="store_true",
        help="移行先の同じギルドの履歴を置き換えます")
    parser.add_argument(
        "--dry-run", action="store_true",
        help="変換内容の件数と合計だけ表示し、書き込みません")
    args = parser.parse_args(argv)

    if not args.guild_id.isdigit():
        parser.error("--guild-id は数字で指定してください")

    users, logs = read_source(args.db)
    store_rows, history_rows, report = build_plan(
        users, logs, args.guild_id)
    result = {"dry_run": args.dry_run, **report}
    if args.dry_run:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    result["source_backup"] = backup_file(
        args.db, args.backup_dir, "games")
    result["store_backup"] = backup_file(
        args.store, args.backup_dir, "store")
    write_store(args.store, store_rows, history_rows, args.guild_id,
                args.replace_history)
    result["checks"] = verify_store(args.store, args.guild_id, report)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
