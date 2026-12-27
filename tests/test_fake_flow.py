# 📌 偽Discordでコマンド・ボタン遷移・チャンネル制限を通す回帰テスト
# 💡 SabaLang本体が入っていない環境では読み飛ばします（CIでは導入済み）

import unittest
from pathlib import Path

try:
    from sabalang.fake import FakeChannel, FakeDiscord, FakeGuild, FakeMember
    from sabalang.loader import load_program
except ImportError:  # 💡 本体未導入の環境向け
    FakeDiscord = None

ROOT = Path(__file__).resolve().parent.parent


@unittest.skipIf(FakeDiscord is None, "SabaLang本体が未導入です")
class FakeFlowTest(unittest.TestCase):
    def make_fake(self, environ=None):
        program = load_program(ROOT / "minasebot.saba")
        member = FakeMember(permissions={"manage_guild", "attach_files"})
        guild = FakeGuild(members=[member])
        fake = FakeDiscord(program, seed=42, environ=environ or {})
        return fake, member, guild

    def test_game_menu_and_extended_flow(self):
        fake, member, guild = self.make_fake(
            {"ENABLE_MESSAGE_CONTENT_INTENT": "true"})
        fake.dispatch_ready()
        fake.dispatch_message("おみくじ", author=member, guild=guild)
        fake.run_command("game", member=member, guild=guild)
        for button in ["game_dice", "game_back", "game_coin", "game_back",
                       "game_rps", "rps_rock", "game_back", "game_high",
                       "game_back", "game_slots", "game_back",
                       "game_blackjack", "bj_stand"]:
            result = fake.dispatch_button(
                button, member=member, guild=guild)
            self.assertTrue(result.actions, button)
        fake.run_command("game", member=member, guild=guild)
        fake.dispatch_button("game_roulette", member=member, guild=guild)
        fake.dispatch_button("roulette_green", member=member, guild=guild)
        fake.run_command("game", member=member, guild=guild)
        fake.dispatch_button("game_quiz", member=member, guild=guild)
        fake.dispatch_button("quiz_1", member=member, guild=guild)
        fake.run_command("game", member=member, guild=guild)
        fake.dispatch_button("game_guess", member=member, guild=guild)
        for button in ["guess_1", "guess_2", "guess_3"]:
            fake.dispatch_button(button, member=member, guild=guild)
        for command in ["profile", "ranking", "game-stats", "game-logs"]:
            result = fake.run_command(command, member=member, guild=guild)
            self.assertTrue(result.actions, command)

    def test_channel_policy_matches_current_env_names(self):
        allowed = FakeChannel(id="200000000000000002", name="general")
        other = FakeChannel(id="200000000000000099", name="other")
        fake, member, guild = self.make_fake({
            "DEFAULT_COMMAND_CHANNELS": "200000000000000002",
            "ENABLE_MESSAGE_CONTENT_INTENT": "true",
        })
        denied = fake.run_command(
            "game", member=member, guild=guild, channel=other)
        self.assertIn("でのみ実行できます",
                      "".join(action.text for action in denied.actions))
        accepted = fake.run_command(
            "game", member=member, guild=guild, channel=allowed)
        self.assertNotIn(
            "でのみ実行できます",
            "".join(action.text for action in accepted.actions))
        # 💡 テキストコマンドは許可チャンネル外では無言で無視します
        self.assertEqual(len(fake.dispatch_message(
            "random", author=member, guild=guild,
            channel=other).actions), 0)
        self.assertGreater(len(fake.dispatch_message(
            "random", author=member, guild=guild,
            channel=allowed).actions), 0)

    def test_text_commands_disabled_by_default(self):
        fake, member, guild = self.make_fake()
        result = fake.dispatch_message(
            "random", author=member, guild=guild)
        self.assertEqual(len(result.actions), 0)


if __name__ == "__main__":
    unittest.main()
