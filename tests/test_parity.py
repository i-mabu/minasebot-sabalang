# 📌 現行TypeScript版との仕様一致を守る回帰テスト
# 💡 ポイント表・おみくじ・クイズ・ルーレットの赤集合など、
# 💡 数値と文面がずれると気づけるように固定します

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DAILY = (ROOT / "modules" / "daily.saba").read_text(encoding="utf-8")
GAMES = (ROOT / "modules" / "games.saba").read_text(encoding="utf-8")
FRAME = (ROOT / "modules" / "frame.saba").read_text(encoding="utf-8")
ENTRY = (ROOT / "minasebot.saba").read_text(encoding="utf-8")


class ParityTest(unittest.TestCase):
    def test_omikuji_seven_fortunes_with_six_fields(self):
        for result in ["【大吉】", "【中吉】", "【小吉】", "【吉】",
                       "【末吉】", "【凶】", "【大凶】"]:
            self.assertIn(result, DAILY)
        for field in ["wish:", "love:", "work:", "money:",
                      "health:", "lucky:"]:
            self.assertEqual(DAILY.count(field), 7, field)
        for color in ["#FF0000", "#00FF00", "#FFFF00", "#00FFFF",
                      "#800080", "#333333", "#000000"]:
            self.assertIn(color, DAILY)

    def test_rare_lists_and_probability(self):
        self.assertEqual(DAILY.count("chance(0.05)"), 2)
        self.assertIn("今日は主人公の日です。", DAILY)
        self.assertIn("💎 今日の超レア", DAILY)

    def test_point_table(self):
        # 💡 拡張ゲームの配当が現行版のポイント表どおりか確かめます
        self.assertIn('settle("blackjack", -10, "lose"', GAMES)
        self.assertIn("delta = 25", GAMES)
        self.assertIn("delta = 5", GAMES)
        self.assertIn("delta = 20", GAMES)
        self.assertIn("delta = -10", GAMES)
        self.assertIn('settle("numberguess", 20, "win"', GAMES)
        self.assertIn("random_int(1, 6)", GAMES)
        self.assertIn('settle("slots", delta, result', GAMES)
        self.assertIn("delta = 50", GAMES)

    def test_roulette_red_numbers(self):
        match = re.search(r"let reds = \[([0-9, ]+)\]", GAMES)
        self.assertIsNotNone(match)
        reds = [int(value) for value in match.group(1).split(",")]
        self.assertEqual(reds, [1, 3, 5, 7, 9, 12, 14, 16, 18, 19,
                                21, 23, 25, 27, 30, 32, 34, 36])

    def test_quiz_questions(self):
        for text in ["JavaScriptで配列の要素数を取得するプロパティは？",
                     "Discord BotのNode.jsでよく使われるライブラリは？",
                     "HTTPのステータスコード404の意味は？",
                     "SQLiteのデータベースファイル拡張子として一般的なのは？"]:
            self.assertIn(text, GAMES)

    def test_channel_policy_env_names(self):
        for name in ["DEFAULT_COMMAND_CHANNELS", "COMMAND_CHANNELS_GAME",
                     "COMMAND_CHANNELS_FRAME", "SUZUSHIRO_DISPLAY_NAME",
                     "ENABLE_MESSAGE_CONTENT_INTENT"]:
            self.assertIn(name, ENTRY)

    def test_frame_limits(self):
        self.assertIn("max_size 8388608", FRAME)
        self.assertIn("max_length 60", FRAME)
        self.assertIn("max_length 40", FRAME)
        self.assertIn("extensions png, jpg, jpeg, webp, gif", FRAME)


if __name__ == "__main__":
    unittest.main()
