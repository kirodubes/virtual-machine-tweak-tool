"""Tests for the messages of VirtualBox; VBoxManage is a stand-in that keeps one value."""

import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(next((ROOT / "usr/share").glob("virtual-machine-tweak-tool*"))))

import vmt_vbox_messages as messages  # noqa: E402


class MessageTests(unittest.TestCase):
    def setUp(self):
        self.value, self.prefs = "", {}
        for patcher in (mock.patch.object(messages, "_run", self.run_), mock.patch.object(messages.shutil, "which", return_value="/x"),
                        mock.patch.object(messages.vmt_config, "load_prefs", lambda: self.prefs),
                        mock.patch.object(messages.vmt_config, "update_prefs", self.prefs.update)):
            patcher.start()
            self.addCleanup(patcher.stop)

    def run_(self, command, _where, key, value=""):
        self.assertEqual(key, "GUI/SuppressMessages")
        if command == "setextradata":
            self.value = value
            return ""
        return f"Value: {self.value}\n" if self.value else "No value set!\n"

    def test_tips_off_but_questions_on(self):
        messages.tips_off_once()
        self.assertEqual(messages.shown(), {"tips": False, "screen": False, "questions": True, "warnings": True})
        self.assertIn("remindAboutMouseIntegration", self.value)
        self.assertNotIn("confirmPowerOffMachine", self.value)

    def test_only_once(self):
        messages.tips_off_once()
        self.value = ""  # Reset All Warnings in VirtualBox
        messages.tips_off_once()
        self.assertEqual(self.value, "")

    def test_own_choice_stays(self):
        self.value = "all"
        messages.tips_off_once()
        self.assertEqual(self.value, "all")
        self.assertEqual(set(messages.shown().values()), {False})

    def test_not_remembered_when_virtualbox_is_silent(self):
        with mock.patch.object(messages, "_run", side_effect=OSError("x")):
            messages.tips_off_once()
        self.assertEqual(self.prefs, {})

    def test_choose_keeps_unknown_names(self):
        self.value = "somethingNew,remindAboutAutoCapture"
        messages.choose(dict.fromkeys(messages.GROUPS, True))
        self.assertEqual(self.value, "somethingNew")
        self.value = "all"
        messages.choose({**dict.fromkeys(messages.GROUPS, False), "questions": True})
        self.assertEqual(messages.shown(), {"tips": False, "screen": False, "questions": True, "warnings": False})
        messages.choose(dict.fromkeys(messages.GROUPS, True))
        self.assertEqual(self.value, "")


if __name__ == "__main__":
    unittest.main()
