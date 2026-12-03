"""Tests for the ledger format checks in develop-workflow's dashboard script."""

import importlib.util
import json
import pathlib
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
SCRIPT = pathlib.Path(__file__).resolve().parents[2] / "skills" / "develop-workflow" / "scripts" / "ledger_dashboard.py"
_spec = importlib.util.spec_from_file_location("ledger_dashboard", SCRIPT)
if _spec is None or _spec.loader is None:
    raise ImportError(f"cannot load {SCRIPT}")
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)

FOR_USER = {
    "time": "2026-12-03T09:00:00+0800", "issue": 41, "what": "Deploy to staging?",
    "context": "c", "problem": "p", "options": ["a", "b"], "recommendation": "a", "done": False,
}
DECISION = {
    "time": "2026-12-03T09:30:00+0800", "issue": 41, "what": "w",
    "context": "c", "problem": "p", "options": ["a", "b"], "chosen": "a", "why": "y",
    "reversible": True, "undo": "u", "authorization": "",
}
LEGACY_FOR_USER = {"time": "2026-11-01T09:00:00+0800", "issue": None, "what": "w", "recommendation": "r", "done": True}
LEGACY_DECISION = {
    "time": "2026-11-01T09:00:00+0800", "issue": 7, "what": "w", "why": "y",
    "reversible": False, "undo": "", "authorization": "",
}


def session(version=L.SCHEMA_VERSION, for_user=(), decisions=()):
    return {
        "schema_version": version, "session": "arch", "role": "architect", "project": "p",
        "interaction": "unattended", "interaction_log": [], "pre_authorizations": [],
        "repository": None, "for_user": list(for_user), "decisions": list(decisions),
        "aligned": None, "updated": "2026-12-03T10:00:00+0800",
    }


def history(version, for_user=(), decisions=()):
    return {"schema_version": version, "for_user": list(for_user), "decisions": list(decisions)}


class OpenSessionFile(unittest.TestCase):
    def test_complete_items_pass(self):
        self.assertEqual(L.check(session(for_user=[FOR_USER], decisions=[DECISION]), L.SESSION_FIELDS, "s"), [])

    def test_item_without_context_problem_options_is_reported(self):
        problems = L.check(session(decisions=[LEGACY_DECISION]), L.SESSION_FIELDS, "s")
        self.assertEqual(problems, ["s: `decisions[0]` lacks context, problem, options, chosen"])

    def test_fewer_than_two_options_is_reported(self):
        item = dict(FOR_USER, options=["only one"])
        problems = L.check(session(for_user=[item]), L.SESSION_FIELDS, "s")
        self.assertEqual(problems, ["s: `for_user[0].options` is not a list of at least two options"])

    def test_options_that_are_not_strings_are_reported(self):
        item = dict(DECISION, options=["a", {"b": 1}])
        problems = L.check(session(decisions=[item]), L.SESSION_FIELDS, "s")
        self.assertEqual(problems, ["s: `decisions[0].options` is not a list of at least two options"])

    def test_schema_3_is_reported(self):
        problems = L.check(session(version=3), L.SESSION_FIELDS, "s")
        self.assertEqual(problems, ["s: field `schema_version` has the value 3, which is not allowed"])


class ArchivedHistory(unittest.TestCase):
    def test_schema_3_history_with_legacy_items_passes(self):
        data = history(3, [LEGACY_FOR_USER], [LEGACY_DECISION])
        self.assertEqual(L.check(data, L.HISTORY_FIELDS, "h", archived=True), [])

    def test_legacy_and_new_items_mix(self):
        data = history(4, [LEGACY_FOR_USER, FOR_USER], [LEGACY_DECISION, DECISION])
        self.assertEqual(L.check(data, L.HISTORY_FIELDS, "h", archived=True), [])

    def test_new_item_after_legacy_item_is_still_checked_in_full(self):
        broken = {key: value for key, value in DECISION.items() if key not in ("problem", "options", "chosen")}
        data = history(4, decisions=[LEGACY_DECISION, broken])
        problems = L.check(data, L.HISTORY_FIELDS, "h", archived=True)
        self.assertEqual(problems, ["h: `decisions[1]` lacks problem, options, chosen"])

    def test_unknown_schema_is_reported(self):
        problems = L.check(history(2), L.HISTORY_FIELDS, "h", archived=True)
        self.assertEqual(problems, ["h: field `schema_version` has the value 2, which is not allowed"])


class Load(unittest.TestCase):
    def test_archive_keeps_schema_3_while_open_files_need_4(self):
        with tempfile.TemporaryDirectory(prefix="ledger-test.", dir="/tmp") as root:
            ledgers = pathlib.Path(root) / ".workflow" / "ledgers"
            (ledgers / "arch" / "archive").mkdir(parents=True)
            (ledgers / "arch" / "session.json").write_text(json.dumps(session(decisions=[DECISION])))
            (ledgers / "arch" / "archive" / "history.json").write_text(
                json.dumps(history(3, [LEGACY_FOR_USER], [LEGACY_DECISION])))
            data = L.load(pathlib.Path(root))
            self.assertEqual([s["problems"] for s in data["sessions"]], [[]])


if __name__ == "__main__":
    unittest.main()
