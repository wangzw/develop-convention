"""Tests for the ledger format checks in develop-workflow's dashboard script."""

import datetime
import importlib.util
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest
from typing import Any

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

    def test_earlier_schema_is_reported_for_migration(self):
        problems = L.check(session(version=5), L.SESSION_FIELDS, "s")
        self.assertEqual(problems, ['s: written at schema 5; move it to schema 6 as references/ledger.md, '
                                    '"Moving from earlier schemas", says'])

    def test_unknown_schema_is_reported(self):
        problems = L.check(session(version=7), L.SESSION_FIELDS, "s")
        self.assertEqual(problems, ["s: field `schema_version` has the value 7, which is not allowed"])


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
    def test_archive_keeps_schema_3_while_open_files_need_5(self):
        with tempfile.TemporaryDirectory(prefix="ledger-test.", dir="/tmp") as root:
            ledgers = pathlib.Path(root) / ".workflow" / "ledgers"
            (ledgers / "arch" / "archive").mkdir(parents=True)
            (ledgers / "arch" / "session.json").write_text(json.dumps(session(decisions=[DECISION])))
            (ledgers / "arch" / "archive" / "history").mkdir()
            (ledgers / "arch" / "archive" / "history" / "2026-11-01.json").write_text(
                json.dumps(history(3, [LEGACY_FOR_USER], [LEGACY_DECISION])))
            data = L.load(pathlib.Path(root))
            self.assertEqual([s["problems"] for s in data["sessions"]], [[]])


NOW = datetime.datetime(2026, 12, 4, 12, 0, 0, tzinfo=datetime.timezone(datetime.timedelta(hours=8)))


def at(hours_ago, minutes=0):
    """A ledger time the given number of hours before NOW."""
    return (NOW - datetime.timedelta(hours=hours_ago, minutes=minutes)).strftime("%Y-%m-%dT%H:%M:%S%z")


def entry(issue, queue_entered=None, segment=None, status="cleaned up", version=L.SCHEMA_VERSION):
    data = {
        "schema_version": version, "kind": "unit", "name": f"unit {issue}", "issue": issue, "task": None,
        "mode": "local", "landing": "train", "plan": None, "plan_status": "dispatched", "plan_waits_for": None,
        "dispatcher": "arch", "engineer": "eng", "branch": f"feature/{issue}-x", "pull_request": None,
        "tip": None, "status": status, "status_inferred": False,
        "depends_on": [], "lands_after": [], "blocked_on": None, "waiting_for": None,
        "owed_by_me": [], "owed_to_me": [], "returned_items": [],
        "queue_entered": queue_entered, "segment": segment, "updated": at(0),
    }
    if version < 6:
        del data["depends_on"], data["lands_after"], data["blocked_on"]
    if version < 5:
        del data["queue_entered"], data["segment"]
    return data


def segment(name, status, built, ended=None, units=(), runs=(), failures=(), outcomes=(), kind="segment"):
    return {
        "schema_version": L.SCHEMA_VERSION, "target": "main", "train_branch": name, "kind": kind,
        "split_from": None, "units": [{"issue": i, "branch": f"feature/{i}-x", "tip": "a" * 40} for i in units],
        "base": "b" * 40, "head": None, "status": status, "runs": list(runs), "failures": list(failures),
        "outcomes": list(outcomes), "built": built, "ended": ended, "updated": at(0),
    }


def run(started, ended, verdict, what="full run"):
    return {"what": what, "link": "gate.log", "started": started, "ended": ended, "verdict": verdict}


def breakage(since, fixed):
    return {"schema_version": L.SCHEMA_VERSION, "target": "main", "since": since, "failing": ["TestX"],
            "last_passed": "c" * 40, "fix": 90, "how": "fix forward", "fixed": fixed, "updated": at(0)}


def file_name(branch):
    return branch.replace("/", "__") + ".json"


class TrainFiles(unittest.TestCase):
    def test_complete_segment_passes(self):
        data = segment("train/main/20261204-010000", "landed", at(3), at(2), [61],
                       [run(at(3), at(2, -30), "pass")], [{"test": "T", "kind": "known intermittent",
                                                         "evidence": "e", "issue": 52}],
                       [{"issue": 61, "outcome": "landed", "why": "passed"}])
        self.assertEqual(L.check(data, L.SEGMENT_FIELDS, "g", allowed=L.SEGMENT_ALLOWED, items=L.SEGMENT_ITEMS,
                         item_allowed=L.SEGMENT_ITEM_ALLOWED), [])

    def test_unknown_status_and_failure_kind_are_reported(self):
        data = segment("train/main/1", "waiting", at(1), failures=[{"test": "T", "kind": "flaky",
                                                                    "evidence": "e", "issue": None}])
        problems = L.check(data, L.SEGMENT_FIELDS, "g", allowed=L.SEGMENT_ALLOWED, items=L.SEGMENT_ITEMS,
                         item_allowed=L.SEGMENT_ITEM_ALLOWED)
        self.assertEqual(problems, ["g: field `status` has the value 'waiting', which is not allowed",
                                    "g: `failures[0].kind` has the value 'flaky', which is not allowed"])

    def test_open_entry_without_queue_fields_is_reported(self):
        data = entry(7)
        del data["segment"]
        self.assertEqual(L.check(data, L.ENTRY_FIELDS, "e"), ["e: field `segment` is missing"])

    def read_segment(self, data, archived=False):
        with tempfile.TemporaryDirectory(prefix="ledger-test.", dir="/tmp") as tmp:
            directory = pathlib.Path(tmp) / "archive" if archived else pathlib.Path(tmp)
            (directory / "train").mkdir(parents=True)
            (directory / "train" / file_name(data["train_branch"])).write_text(json.dumps(data))
            return L.read_train(directory, "eng/archive" if archived else "eng", archived=archived)[1]

    def test_ended_segment_left_in_an_open_status_is_reported(self):
        data = segment("train/main/20261205-003630", "failed", at(1), at(0, 30), [129],
                       [run(at(1), at(0, 40), "fail")],
                       outcomes=[{"issue": 129, "outcome": "ejected", "why": "fails on its own"}])
        self.assertEqual(self.read_segment(data),
                         ["eng/train/train__main__20261205-003630.json: `ended` is set but `status` 'failed' "
                          "is not one of bisected, landed, voided"])

    def test_segment_in_an_ended_status_without_ended_is_reported(self):
        data = segment("train/main/1", "landed", at(1), None, [61],
                       outcomes=[{"issue": 61, "outcome": "landed", "why": "passed"}])
        self.assertEqual(self.read_segment(data),
                         ["eng/train/train__main__1.json: `status` 'landed' has ended but `ended` is null"])

    def test_archived_segment_in_an_open_status_is_reported(self):
        data = segment("train/main/1", "checking", at(1), units=[61])
        self.assertEqual(self.read_segment(data, archived=True),
                         ["eng/archive/train/train__main__1.json: archived but `status` 'checking' has not ended"])

    def read_breakage(self, data, archived):
        with tempfile.TemporaryDirectory(prefix="ledger-test.", dir="/tmp") as tmp:
            directory = pathlib.Path(tmp) / "archive" if archived else pathlib.Path(tmp)
            (directory / "breaks").mkdir(parents=True)
            (directory / "breaks" / "main__20261204-010000.json").write_text(json.dumps(data))
            return L.read_train(directory, "eng/archive" if archived else "eng", archived=archived)[1]

    def landed_at_schema_5(self):
        return dict(segment("train/main/20261204-051611", "landed", at(3), at(2), [61],
                            [run(at(3), at(2, -30), "pass")],
                            outcomes=[{"issue": 61, "outcome": "landed", "why": "passed"}]), schema_version=5)

    def test_archived_segment_from_an_earlier_schema_is_not_reported(self):
        self.assertEqual(self.read_segment(self.landed_at_schema_5(), archived=True), [])

    def test_archived_breakage_from_an_earlier_schema_is_not_reported(self):
        data = dict(breakage(at(3), at(2)), schema_version=5)
        self.assertEqual(self.read_breakage(data, archived=True), [])

    def test_open_segment_from_an_earlier_schema_is_reported(self):
        self.assertEqual(self.read_segment(self.landed_at_schema_5()),
                         ["eng/train/train__main__20261204-051611.json: written at schema 5; move it to schema 6 "
                          "as references/ledger.md, \"Moving from earlier schemas\", says"])

    def test_archived_schema_4_entry_needs_no_queue_fields(self):
        self.assertEqual(L.check(entry(7, version=4), L.entry_fields(entry(7, version=4)), "e", archived=True), [])

    def test_archived_entry_whose_status_is_not_cleaned_up_is_reported(self):
        with tempfile.TemporaryDirectory(prefix="ledger-test.", dir="/tmp") as root:
            archive = pathlib.Path(root)
            (archive / "1.json").write_text(json.dumps(dict(entry(1), kind="task", status="implementing")))
            (archive / "2.json").write_text(json.dumps(entry(2)))
            _, problems = L.read_entries(archive, "eng/archive", archived=True)
            self.assertEqual(problems, ["eng/archive/1.json: archived while `status` is 'implementing', "
                                        "not 'cleaned up'"])


class Activity(unittest.TestCase):
    def info(self, role, updated):
        return dict(session(), role=role, updated=updated)

    def test_engineer_writing_within_its_limit_is_not_stale(self):
        found = L.activity(self.info("engineer", at(0, 20)), [dict(entry(7, status="implementing"), updated=at(0, 25))],
                           [], [], NOW)
        self.assertEqual((found["quiet_for"], found["stale"], found["inactive"]), (20 * 60, False, False))

    def test_engineer_quiet_past_its_limit_with_open_work_is_stale(self):
        work = dict(entry(7, status="on the train"), updated=at(0, 40))
        found = L.activity(self.info("engineer", at(0, 50)), [work], [], [], NOW)
        self.assertEqual((found["last_write"], found["quiet_for"], found["stale"]), (at(0, 40), 40 * 60, True))

    def test_latest_write_may_be_a_segment_file(self):
        current = dict(segment("train/main/1", "checking", at(1), units=[7]), updated=at(0, 5))
        found = L.activity(self.info("engineer", at(1)), [dict(entry(7, status="on the train"), updated=at(1))],
                           [current], [], NOW)
        self.assertEqual((found["quiet_for"], found["stale"]), (5 * 60, False))

    def test_architect_has_a_longer_limit(self):
        found = L.activity(self.info("architect", at(2, 50)), [dict(entry(7, status="in review"), updated=at(2, 50))], [],
                           [], NOW)
        self.assertFalse(found["stale"])
        found = L.activity(self.info("architect", at(3, 10)), [dict(entry(7, status="in review"), updated=at(3, 10))], [], [],
                           NOW)
        self.assertTrue(found["stale"])

    def test_session_without_open_work_is_not_stale(self):
        found = L.activity(self.info("engineer", at(2)), [], [], [], NOW)
        self.assertEqual((found["stale"], found["inactive"]), (False, False))

    def test_session_quiet_for_over_a_day_is_inactive_not_stale(self):
        found = L.activity(self.info("engineer", at(30)), [dict(entry(7, status="implementing"), updated=at(30))],
                           [], [], NOW)
        self.assertEqual((found["stale"], found["inactive"]), (False, True))

    def test_time_in_the_future_is_not_taken_as_the_last_write(self):
        work = dict(entry(7, status="implementing"), updated=at(0, 40))
        found = L.activity(self.info("engineer", at(-1)), [work], [], [], NOW)
        self.assertEqual((found["last_write"], found["quiet_for"], found["stale"]), (at(0, 40), 40 * 60, True))

    def test_load_reports_a_time_in_the_future(self):
        with tempfile.TemporaryDirectory(prefix="ledger-test.", dir="/tmp") as root:
            ledgers = pathlib.Path(root) / ".workflow" / "ledgers"
            (ledgers / "arch").mkdir(parents=True)
            (ledgers / "arch" / "session.json").write_text(json.dumps(dict(session(), updated=at(-1, -10))))
            (ledgers / "arch" / "7.json").write_text(json.dumps(dict(entry(7, status="in review"), updated=at(0, -2))))
            data = L.load(pathlib.Path(root), NOW)
            self.assertEqual(data["sessions"][0]["problems"],
                             [f"arch/session.json: `updated` {at(-1, -10)} is 70 minutes after the time the ledgers "
                              "were read; write times from `date`"])

    def test_load_reports_activity_per_session(self):
        with tempfile.TemporaryDirectory(prefix="ledger-test.", dir="/tmp") as root:
            ledgers = pathlib.Path(root) / ".workflow" / "ledgers"
            (ledgers / "arch").mkdir(parents=True)
            (ledgers / "arch" / "session.json").write_text(json.dumps(dict(session(), updated=at(0, 10))))
            data = L.load(pathlib.Path(root), NOW)
            self.assertEqual(data["sessions"][0]["activity"]["quiet_for"], 10 * 60)


class Remote(unittest.TestCase):
    def sessions(self, entries=(), segments=()):
        return [{"dir": "eng", "entries": list(entries), "segments": list(segments)}]

    def remote(self, branches=(), pull_requests=()):
        return {"branches": list(branches), "pull_requests": [{"number": n, "head": h} for n, h in pull_requests],
                "errors": []}

    def test_branch_and_pull_request_of_a_cleaned_up_unit_are_left_over(self):
        found = L.remote_leftovers(self.sessions([entry(127, status="cleaned up")]),
                                   self.remote(["main", "task/127-split"], [(146, "task/127-split")]))
        self.assertEqual(found, [
            "origin/task/127-split: unit #127 is cleaned up; delete the branch once its content is on the target branch",
            "pull request #146 on task/127-split: unit #127 is cleaned up; close it",
        ])

    def test_probe_branch_of_an_issue_without_open_entry_is_left_over(self):
        found = L.remote_leftovers(self.sessions(), self.remote(["probe/80-fix", "task/122-no-sudo"]))
        self.assertEqual(found, [
            "origin/probe/80-fix: no open entry has issue #80; delete the branch once its content is on the target branch",
            "origin/task/122-no-sudo: no open entry has issue #122; delete the branch once its content is on the target branch",
        ])

    def test_branch_of_a_unit_in_progress_is_not_left_over(self):
        entries = [entry(127, status="cleaned up"), dict(entry(127, status="on the train"))]
        found = L.remote_leftovers(self.sessions(entries), self.remote(["task/127-split"], [(146, "task/127-split")]))
        self.assertEqual(found, [])

    def test_long_lived_branches_are_ignored(self):
        found = L.remote_leftovers(self.sessions(), self.remote(["main", "release-1.2", "gh-pages"]))
        self.assertEqual(found, [])

    def test_train_branch_of_an_ended_segment_is_left_over(self):
        segments = [segment("train/main/1", "checking", at(1)), segment("train/main/0", "landed", at(2), ended=at(1))]
        found = L.remote_leftovers(self.sessions(segments=segments),
                                   self.remote(["train/main/1", "train/main/0"], [(150, "train/main/1"),
                                                                                  (149, "train/main/0")]))
        self.assertEqual(found, [
            "origin/train/main/0: no segment that has not ended holds it; delete the branch",
            "pull request #149 on train/main/0: no segment that has not ended holds it; close it",
        ])

    def test_listing_errors_are_reported(self):
        found = L.remote_leftovers(self.sessions(), dict(self.remote(), errors=["gh pr list failed: auth"]))
        self.assertEqual(found, ["origin: gh pr list failed: auth"])

    def test_load_lists_leftovers_from_the_remote(self):
        with tempfile.TemporaryDirectory(prefix="ledger-test.", dir="/tmp") as root:
            ledgers = pathlib.Path(root) / ".workflow" / "ledgers"
            (ledgers / "eng").mkdir(parents=True)
            (ledgers / "eng" / "session.json").write_text(json.dumps(dict(session(), session="eng", role="engineer")))
            (ledgers / "eng" / "127.json").write_text(json.dumps(entry(127, status="cleaned up")))
            asked = []

            def remote(hosted):
                asked.append(hosted)
                return self.remote(["task/127-split"])

            data = L.load(pathlib.Path(root), NOW, remote=remote)
            self.assertEqual((asked, data["remote"]), ([False], [
                "origin/task/127-split: unit #127 is cleaned up; delete the branch once its content is on the target branch"]))
            self.assertEqual(L.load(pathlib.Path(root), NOW)["remote"], [])

    def test_remote_state_reads_branches_from_git(self):
        with tempfile.TemporaryDirectory(prefix="ledger-test.", dir="/tmp") as root:
            origin, work = pathlib.Path(root) / "origin.git", pathlib.Path(root) / "work"
            git = ["git", "-c", "user.name=t", "-c", "user.email=t@example.com"]
            subprocess.run(["git", "init", "-q", "--bare", str(origin)], check=True)
            subprocess.run(["git", "init", "-q", "-b", "main", str(work)], check=True)
            subprocess.run(git + ["-C", str(work), "commit", "-q", "--allow-empty", "-m", "x"], check=True)
            subprocess.run(["git", "-C", str(work), "remote", "add", "origin", str(origin)], check=True)
            subprocess.run(["git", "-C", str(work), "push", "-q", "origin", "main", "main:probe/80-fix"], check=True)
            found = L.remote_state(work, hosted=False)
            self.assertEqual(found, {"branches": ["main", "probe/80-fix"], "pull_requests": [], "errors": []})
            self.assertIsNone(L.remote_state(pathlib.Path(root), hosted=False))


class Trains(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="ledger-test.", dir="/tmp")
        self.root = pathlib.Path(self.tmp.name)
        self.eng = self.root / ".workflow" / "ledgers" / "eng"
        for sub in ("train", "breaks", "archive/train", "archive/breaks"):
            (self.eng / sub).mkdir(parents=True)
        info = dict(session(), session="eng", role="engineer")
        (self.eng / "session.json").write_text(json.dumps(info))

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, sub, name, data):
        (self.eng / sub / name).write_text(json.dumps(data))

    def build(self):
        # Landed 2 hours ago: #61 and #66, queued 3 and 4 hours ago; a known intermittent failure.
        landed = segment("train/main/20261204-090000", "landed", at(3), at(2), [61, 66],
                         [run(at(3), at(2, 20), "pass")],
                         [{"test": "T", "kind": "known intermittent", "evidence": "e", "issue": 52}],
                         [{"issue": 61, "outcome": "landed", "why": "p"}, {"issue": 66, "outcome": "landed", "why": "p"}])
        # Bisected 5 hours ago: #70 ejected, #71 landed through the part split off for it.
        bisected = segment("train/main/20261204-060000", "bisected", at(6), at(5), [71, 70],
                           [run(at(6), at(5, 30), "fail")],
                           [{"test": "U", "kind": "counts", "evidence": "e", "issue": None}],
                           [{"issue": 71, "outcome": "landed", "why": "p"}, {"issue": 70, "outcome": "ejected", "why": "f"}])
        # Landed three days ago: outside the 24-hour window, inside the 7-day one.
        old = segment("train/main/20261201-120000", "landed", at(73), at(72), [50],
                      [run(at(73), at(72, 20), "pass")], outcomes=[{"issue": 50, "outcome": "landed", "why": "p"}])
        part = segment("train/main/20261204-063000", "landed", at(5, 30), at(5, 5), [71],
                       [run(at(5, 30), at(5, 10), "pass")], outcomes=[{"issue": 71, "outcome": "landed", "why": "p"}],
                       kind="bisection part")
        part["split_from"] = bisected["train_branch"]
        for data in (landed, bisected, part, old):
            self.write("archive/train", file_name(data["train_branch"]), data)
        current = segment("train/main/20261204-113000", "checking", at(0, 30), units=[80],
                          runs=[run(at(0, 30), None, None)])
        self.write("train", file_name(current["train_branch"]), current)
        self.write("archive/breaks", "main__20261204-000000.json", breakage(at(12), at(10)))
        self.write("archive", "61.json", entry(61, at(3)))
        self.write("archive", "66.json", entry(66, at(4)))
        self.write("archive", "71.json", entry(71, at(7)))
        self.write("archive", "50.json", entry(50, at(74)))
        (self.eng / "80.json").write_text(json.dumps(entry(80, at(1), current["train_branch"], "on the train")))
        (self.eng / "85.json").write_text(json.dumps(entry(85, at(0, 10), None, "on the train")))
        return L.load(self.root, now=NOW)

    def test_files_pass_the_format_check(self):
        data = self.build()
        self.assertEqual(data["sessions"][0]["problems"], [])

    def test_open_segments_and_waiting_work_branches(self):
        trains = self.build()["trains"]
        train = trains["targets"]["main"]
        self.assertEqual([s["train_branch"] for s in train["open"]], ["train/main/20261204-113000"])
        self.assertEqual([w["issue"] for w in trains["waiting"]], [85])
        self.assertIsNone(train["broken"])
        self.assertEqual([s["train_branch"] for s in train["recent"]][:3],
                         ["train/main/20261204-090000", "train/main/20261204-060000", "train/main/20261204-063000"])

    def test_integration_group_waits_under_its_units(self):
        # The units of an integration group keep `integrated` while their integration branch is in the queue.
        self.build()
        for issue, queued, held in ((240, at(0, 5), None), (241, at(0, 5), None),
                                    (250, at(0, 20), "train/main/20261204-113000"), (260, None, None)):
            (self.eng / f"{issue}.json").write_text(json.dumps(entry(issue, queued, held, "integrated")))
        data = L.load(self.root, now=NOW)
        self.assertEqual([w["issue"] for w in data["trains"]["waiting"]], [85, 240, 241])
        self.assertEqual(data["sessions"][0]["problems"], [])

    def test_metrics_over_the_last_day(self):
        day = self.build()["trains"]["targets"]["main"]["metrics"]["24h"]
        self.assertEqual(day["units_landed"], 3)
        self.assertEqual(day["segments_landed"], 2)
        # #61 waited 1 h, #71 1 h 55 min and #66 2 h until the segments that landed them ended.
        self.assertEqual(day["queue_to_land"], {"count": 3, "median": 6900, "p90": 7200})
        # First full runs of 40, 30 and 20 minutes.
        self.assertEqual(day["run_time"], {"count": 3, "median": 1800})
        self.assertEqual(day["first_pass"], {"passed": 1, "of": 2})
        self.assertEqual(day["bisections"], 1)
        self.assertEqual(day["outcomes"], {"landed": 3, "ejected": 1, "dropped": 0, "returned to waiting": 0})
        self.assertEqual(day["failures"], {"infrastructure": 0, "known intermittent": 1, "new intermittent": 0, "counts": 1})
        self.assertEqual(day["breaks"], {"found": 1, "fixed": 1, "median_to_fix": 7200})

    def test_bisection_part_outcomes_are_not_counted_twice(self):
        parent = segment("train/main/1", "bisected", at(3), at(2), [70],
                         outcomes=[{"issue": 70, "outcome": "ejected", "why": "f"}])
        part = segment("train/main/2", "voided", at(3), at(2, 30), [70], kind="bisection part",
                       outcomes=[{"issue": 70, "outcome": "ejected", "why": "f"}])
        day = L.metrics([parent, part], [], {}, NOW, L.WINDOWS["24h"])
        self.assertEqual(day["outcomes"]["ejected"], 1)

    def test_week_includes_older_segments(self):
        week = self.build()["trains"]["targets"]["main"]["metrics"]["7d"]
        self.assertEqual(week["units_landed"], 4)
        self.assertEqual(week["segments_landed"], 3)

    def test_file_name_must_match_train_branch(self):
        data = segment("train/main/1", "checking", at(1))
        self.write("train", "wrong.json", data)
        problems = L.load(self.root, now=NOW)["sessions"][0]["problems"]
        self.assertEqual(problems, ["eng/train/wrong.json: `train_branch` differs from the file name"])

    def test_trains_option_prints_the_train_data(self):
        self.build()
        result = subprocess.run([sys.executable, "-B", str(SCRIPT), str(self.root), "--trains"],
                                capture_output=True, text=True, check=True)
        printed = json.loads(result.stdout)
        self.assertEqual([w["issue"] for w in printed["waiting"]], [85])
        main = [t for t in printed["targets"] if (t["project"], t["target"]) == (self.root.name, "main")]
        self.assertIn("24h", main[0]["metrics"])

    def test_open_breakage_marks_the_target_broken(self):
        self.write("breaks", "main__20261204-110000.json", breakage(at(1), None))
        train = L.load(self.root, now=NOW)["trains"]["targets"]["main"]
        self.assertEqual(train["broken"]["since"], at(1))


def make_project(root, repository=None, issue=116, mode="local"):
    """A project with an architect and an engineer; the unit `issue` waits for the train and for the user."""
    ledgers = root / ".workflow" / "ledgers"
    for name, role in (("arch", "architect"), ("eng", "engineer")):
        (ledgers / name).mkdir(parents=True)
        info = dict(session(), session=name, role=role, repository=repository, updated=at(0))
        if role == "architect":
            info["for_user"] = [dict(FOR_USER, issue=issue, what=f"Deploy {root.name}?")]
            info["decisions"] = [dict(DECISION, issue=issue, what=f"Chose for {root.name}")]
        (ledgers / name / "session.json").write_text(json.dumps(info))
        unit = dict(entry(issue, at(1), None, "on the train"), mode=mode, name=f"unit of {root.name}")
        (ledgers / name / f"{issue}.json").write_text(json.dumps(unit))
    return root


class Projects(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="ledger-test.", dir="/tmp")
        self.base = pathlib.Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def roots(self, *names, **kwargs):
        return [make_project(self.base / name, **kwargs) for name in names]

    def test_label_is_the_basename_and_takes_the_parent_where_basenames_collide(self):
        roots = [pathlib.Path("/w/a/app"), pathlib.Path("/w/b/app"), pathlib.Path("/w/deploy")]
        self.assertEqual(L.project_labels(roots), ["a/app", "b/app", "deploy"])
        same_parent = [pathlib.Path("/w/x/a/app"), pathlib.Path("/w/y/a/app")]
        self.assertEqual(L.project_labels(same_parent), ["x/a/app", "y/a/app"])

    def test_two_roots_are_merged_with_their_labels(self):
        app, deploy = self.roots("app", "deploy")
        data = L.load_all([app, deploy], NOW)
        self.assertEqual((data["project"], data["labelled"]), ("app, deploy", True))
        self.assertEqual([p["label"] for p in data["projects"]], ["app", "deploy"])
        self.assertEqual([(s["project"], s["dir"]) for s in data["sessions"]],
                         [("app", "arch"), ("app", "eng"), ("deploy", "arch"), ("deploy", "eng")])
        self.assertEqual([s["problems"] for s in data["sessions"]], [[]] * 4)

    def test_each_project_keeps_its_own_repository(self):
        app = make_project(self.base / "app", repository="org/app", mode="hosted")
        deploy = make_project(self.base / "deploy", repository="org/deploy", mode="hosted")
        data = L.load_all([app, deploy], NOW)
        self.assertEqual([(p["label"], p["repository"]) for p in data["projects"]],
                         [("app", "org/app"), ("deploy", "org/deploy")])

    def test_trains_of_the_same_target_and_issue_stay_apart(self):
        self.build_segments()
        data = L.load_all(self.roots_made, NOW)
        self.assertEqual([(t["project"], t["target"]) for t in data["trains"]["targets"]],
                         [("app", "main"), ("deploy", "main")])
        self.assertEqual([(w["project"], w["issue"]) for w in data["trains"]["waiting"]],
                         [("app", 116), ("deploy", 116)])

    def build_segments(self):
        self.roots_made = self.roots("app", "deploy")
        for root in self.roots_made:
            current = segment("train/main/20261204-113000", "checking", at(0, 30), units=[80])
            train = root / ".workflow" / "ledgers" / "eng" / "train"
            train.mkdir()
            (train / file_name(current["train_branch"])).write_text(json.dumps(current))

    def test_remote_is_listed_per_root_and_labelled(self):
        app, deploy = self.roots("app", "deploy")
        asked = []

        def remote(label, branch):
            def listing(hosted):
                asked.append((label, hosted))
                return {"branches": [branch], "pull_requests": [], "errors": []}
            return listing

        data = L.load_all([app, deploy], NOW, remotes=[remote("app", "probe/80-x"), remote("deploy", "probe/81-y")])
        self.assertEqual(asked, [("app", False), ("deploy", False)])
        self.assertEqual(data["remote"], [
            {"project": "app", "problem": "origin/probe/80-x: no open entry has issue #80; "
                                          "delete the branch once its content is on the target branch"},
            {"project": "deploy", "problem": "origin/probe/81-y: no open entry has issue #81; "
                                             "delete the branch once its content is on the target branch"},
        ])

    def test_single_root_is_not_labelled(self):
        (app,) = self.roots("app")
        data = L.load_all([app], NOW)
        self.assertEqual((data["project"], data["labelled"]), ("app", False))

    def test_same_root_given_twice_is_read_once(self):
        (app,) = self.roots("app")
        data = L.load_all([app, app / "."], NOW)
        self.assertEqual(len(data["sessions"]), 2)

    def test_cli_reads_several_roots(self):
        self.build_segments()
        app, deploy = self.roots_made
        result = subprocess.run([sys.executable, "-B", str(SCRIPT), str(app), str(deploy), "--trains"],
                                capture_output=True, text=True, check=True)
        printed = json.loads(result.stdout)
        self.assertEqual([(t["project"], t["target"]) for t in printed["targets"]], [("app", "main"), ("deploy", "main")])
        result = subprocess.run([sys.executable, "-B", str(SCRIPT), str(app), str(deploy)],
                                capture_output=True, text=True, check=True)
        self.assertEqual(result.stderr, "")
        written = app / ".workflow" / "dashboard.html"
        self.assertTrue(written.is_file())
        self.assertFalse((deploy / ".workflow" / "dashboard.html").exists())
        self.assertIn('"project": "app, deploy"', written.read_text(encoding="utf-8"))


NODE = shutil.which("node")


def render_page(data):
    """Run the page's script under node with a stand-in DOM; return the header's project and the main HTML."""
    if NODE is None:
        raise unittest.SkipTest("node is needed to run the page's script")
    html = L.page(data)
    script =html[html.index("<script>") + len("<script>"):html.rindex("</script>")]
    stub = ("const elements = {};\n"
            "const document = { addEventListener() {}, getElementById(id) {"
            " return elements[id] || (elements[id] = { textContent: '', innerHTML: '' }); } };\n")
    tail = "\nprocess.stdout.write(JSON.stringify({ project: elements.project.textContent, main: elements.main.innerHTML }));\n"
    result = subprocess.run([NODE, "-"], input=stub + script + tail, capture_output=True, text=True, check=True)
    if result.stderr:
        raise AssertionError(result.stderr)
    return json.loads(result.stdout)


@unittest.skipUnless(NODE, "node is needed to run the page's script")
class Page(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="ledger-test.", dir="/tmp")
        self.base = pathlib.Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_hosted_links_use_each_projects_repository(self):
        app = make_project(self.base / "app", repository="org/app", mode="hosted")
        deploy = make_project(self.base / "deploy", repository="org/deploy", mode="hosted")
        shown = render_page(L.load_all([app, deploy], NOW))["main"]
        for label in ("app", "deploy"):
            start = shown.index(f'data-card="unit:{label}:116"')
            card = shown[start:shown.index("</details>", start)]
            self.assertIn(f"https://github.com/org/{label}/issues/116", card)
        waiting = shown[shown.index("Waiting:"):]
        self.assertIn("https://github.com/org/deploy/issues/116", waiting[:waiting.index("</div>")])

    def test_same_issue_in_two_projects_gives_two_cards(self):
        app = make_project(self.base / "app")
        deploy = make_project(self.base / "deploy")
        shown = render_page(L.load_all([app, deploy], NOW))
        self.assertIn('data-card="unit:app:116"', shown["main"])
        self.assertIn('data-card="unit:deploy:116"', shown["main"])
        self.assertIn("unit of app", shown["main"])
        self.assertIn("unit of deploy", shown["main"])

    def test_several_roots_show_project_labels(self):
        app = make_project(self.base / "app")
        deploy = make_project(self.base / "deploy")
        shown = render_page(L.load_all([app, deploy], NOW))
        self.assertEqual(shown["project"], "app, deploy")
        self.assertIn('<span class="badge project">deploy</span>', shown["main"])

    def test_single_root_shows_no_project_label(self):
        app = make_project(self.base / "app")
        shown = render_page(L.load_all([app], NOW))
        self.assertEqual(shown["project"], "app")
        self.assertNotIn("badge project", shown["main"])
        self.assertIn('data-card="unit:app:116"', shown["main"])


def task_views(root, arch, eng):
    """A project whose task 1 has the architect's entry `arch` and the engineer's `eng`, each (status, archived, hours ago)."""
    ledgers = root / ".workflow" / "ledgers"
    for name, role, (status, archived, hours) in (("arch", "architect", arch), ("eng", "engineer", eng)):
        directory = ledgers / name / "archive" if archived else ledgers / name
        directory.mkdir(parents=True, exist_ok=True)
        (ledgers / name / "session.json").write_text(json.dumps(dict(session(), session=name, role=role, updated=at(0))))
        task = dict(entry(1), kind="task", name="the task", status=status, updated=at(hours))
        (directory / "1.json").write_text(json.dumps(task))
    return root


def task_summary(shown, project="p"):
    start = shown.index(f'data-card="task:{project}:1"')
    return shown[start:shown.index("</summary>", start)]


@unittest.skipUnless(NODE, "node is needed to run the page's script")
class EntryShown(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="ledger-test.", dir="/tmp")
        self.base = pathlib.Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_open_entry_prevails_over_an_archived_one(self):
        root = task_views(self.base / "p", arch=("cleaned up", False, 0), eng=("implementing", True, 5))
        summary = task_summary(render_page(L.load_all([root], NOW))["main"])
        self.assertIn("cleaned up", summary)
        self.assertNotIn("implementing", summary)

    def test_among_archived_entries_the_latest_prevails(self):
        root = task_views(self.base / "p", arch=("cleaned up", True, 0), eng=("implementing", True, 5))
        summary = task_summary(render_page(L.load_all([root], NOW))["main"])
        self.assertIn("cleaned up", summary)
        self.assertNotIn("implementing", summary)

    def test_engineer_entry_prevails_among_open_entries(self):
        root = task_views(self.base / "p", arch=("implementing", False, 0), eng=("on the train", False, 5))
        summary = task_summary(render_page(L.load_all([root], NOW))["main"])
        self.assertIn("on the train", summary)


def dependency_project(root, arch=(), eng=(), arch_archived=(), eng_archived=()):
    """A project whose architect and engineer hold the given entries, open and archived."""
    ledgers = root / ".workflow" / "ledgers"
    for name, role, open_entries, archived in (("arch", "architect", arch, arch_archived),
                                               ("eng", "engineer", eng, eng_archived)):
        (ledgers / name / "archive").mkdir(parents=True)
        (ledgers / name / "session.json").write_text(json.dumps(dict(session(), session=name, role=role, updated=at(0))))
        for data in open_entries:
            (ledgers / name / f"{data['issue']}.json").write_text(json.dumps(data))
        for data in archived:
            (ledgers / name / "archive" / f"{data['issue']}.json").write_text(json.dumps(data))
    return root


def unit(issue, status="implementing", depends_on=(), lands_after=(), blocked_on: str | None = None,
         **fields) -> dict[str, Any]:
    return dict(entry(issue, status=status), depends_on=[{"issue": i, "until": u, "items": items}
                                                         for i, u, items in depends_on],
                lands_after=list(lands_after), blocked_on=blocked_on, **fields)


class DependencyFields(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="ledger-test.", dir="/tmp")
        self.root = pathlib.Path(self.tmp.name) / "p"

    def tearDown(self):
        self.tmp.cleanup()

    def problems(self, name="eng", **entries):
        data = L.load(dependency_project(self.root, **entries), NOW)
        return next(s for s in data["sessions"] if s["dir"] == name)["problems"]

    def test_complete_entry_passes(self):
        data = unit(311, "queued not started", [(240, "integrated", None), (217, "merged", "end-to-end tests")],
                    [312], "dependency")
        self.assertEqual(L.check(data, L.ENTRY_FIELDS, "e", items=L.ENTRY_ITEMS, item_allowed=L.ENTRY_ITEM_ALLOWED), [])

    def test_open_schema_5_entry_is_reported_once_for_migration(self):
        self.assertEqual(self.problems(eng=[entry(7, status="implementing", version=5)]),
                         ['eng/7.json: written at schema 5; move it to schema 6 as references/ledger.md, '
                          '"Moving from earlier schemas", says'])

    def test_archived_schema_5_entry_passes(self):
        self.assertEqual(self.problems(eng_archived=[dict(entry(7, version=5), updated=at(1))]), [])

    def test_values_outside_the_enumerations_are_reported(self):
        data = unit(7, depends_on=[(5, "landed", None)], blocked_on="review")
        self.assertEqual(self.problems(eng=[data]), [
            "eng/7.json: field `blocked_on` has the value 'review', which is not allowed",
            "eng/7.json: `depends_on[0].until` has the value 'landed', which is not allowed",
        ])

    def test_wrong_types_in_the_new_fields_are_reported(self):
        data = unit(7, depends_on=[("5", "merged", 3)], lands_after=["312"])
        data["depends_on"].append({"issue": 6, "until": "merged"})
        self.assertEqual(self.problems(eng=[data]), [
            "eng/7.json: `depends_on[1]` lacks items",
            "eng/7.json: `depends_on[0].issue` is not an issue number",
            "eng/7.json: `depends_on[0].items` is neither a string nor null",
            "eng/7.json: `lands_after` holds something other than issue numbers",
        ])
        self.assertEqual(L.check(dict(unit(8), depends_on={}, blocked_on=1), L.ENTRY_FIELDS, "e"),
                         ["e: field `depends_on` has the wrong type", "e: field `blocked_on` has the wrong type"])

    def test_long_wait_texts_are_reported_with_their_length(self):
        fine = unit(7, blocked_on="ci", waiting_for="w" * 200)
        long = unit(8, plan_status="outline only", plan_waits_for="p" * 1042, blocked_on="architect",
                    waiting_for="w" * 201)
        found = self.problems(name="arch", arch=[fine, long])
        self.assertEqual(found, [
            "arch/8.json: `waiting_for` is 201 characters, over 200; rewrite it as one sentence naming what it "
            "waits on, with progress and history left to the reports and the issue",
            "arch/8.json: `plan_waits_for` is 1042 characters, over 200; rewrite it as one sentence naming what it "
            "waits on, with progress and history left to the reports and the issue",
        ])

    def test_long_wait_text_in_an_archived_entry_is_left_alone(self):
        self.assertEqual(self.problems(eng_archived=[dict(entry(7), waiting_for="w" * 500, updated=at(1))]), [])


class DependenciesMet(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="ledger-test.", dir="/tmp")
        self.root = pathlib.Path(self.tmp.name) / "p"

    def tearDown(self):
        self.tmp.cleanup()

    def load(self, **entries):
        return L.load(dependency_project(self.root, **entries), NOW)

    def session_of(self, data, name):
        return next(s for s in data["sessions"] if s["dir"] == name)

    def waiting(self, blocked_on: str | None = "dependency"):
        return unit(311, "queued not started", [(240, "integrated", None), (217, "merged", "end-to-end tests")],
                    [312], blocked_on)

    def test_unit_blocked_on_dependencies_all_met_is_reported(self):
        data = self.load(eng=[self.waiting(), unit(240, "integrated"), unit(312, "on the train")],
                         eng_archived=[dict(entry(217), updated=at(1))])
        self.assertEqual(self.session_of(data, "eng")["problems"], [
            "eng/311.json: every dependency has reached its `until` (#240 integrated, #217 cleaned up) while "
            "`blocked_on` is 'dependency'; the unit can proceed"])

    def test_dependency_reached_by_a_later_status(self):
        data = self.load(eng=[self.waiting(), unit(240, "merged"), unit(217, "merged")])
        self.assertIn("the unit can proceed", " ".join(self.session_of(data, "eng")["problems"]))
        approved = unit(9, "queued not started", [(8, "approved", None)], blocked_on="dependency")
        data = L.load(dependency_project(pathlib.Path(self.tmp.name) / "q", eng=[approved, unit(8, "on the train")]),
                      NOW)
        self.assertEqual(self.session_of(data, "eng")["problems"], [
            "eng/9.json: every dependency has reached its `until` (#8 on the train) while `blocked_on` is "
            "'dependency'; the unit can proceed"])

    def test_partly_met_dependencies_are_not_reported(self):
        data = self.load(eng=[self.waiting(), unit(240, "integrated"), unit(217, "on the train")])
        self.assertEqual(self.session_of(data, "eng")["problems"], [])
        marked = next(e for e in self.session_of(data, "eng")["entries"] if e["issue"] == 311)
        self.assertEqual([(d["issue"], d["status"], d["met"]) for d in marked["_depends_on"]],
                         [(240, "integrated", True), (217, "on the train", False)])
        self.assertEqual(marked["_lands_after"], [{"issue": 312, "status": None, "met": False}])

    def test_met_dependencies_are_not_reported_once_the_unit_proceeds(self):
        data = self.load(eng=[self.waiting(blocked_on=None), unit(240, "merged"), unit(217, "merged")])
        self.assertEqual(self.session_of(data, "eng")["problems"], [])

    def test_old_archived_dependency_is_read_and_counts_as_landed(self):
        root = dependency_project(self.root, eng=[self.waiting(), unit(240, "integrated")])
        old = root / ".workflow" / "ledgers" / "eng" / "archive" / "217.json"
        old.write_text(json.dumps(dict(entry(217), updated=days_ago(40))))
        age(old, 40)
        data = L.load(root, NOW)
        self.assertEqual(len(self.session_of(data, "eng")["problems"]), 1)
        marked = next(e for e in self.session_of(data, "eng")["entries"] if e["issue"] == 311)
        self.assertEqual([d["met"] for d in marked["_depends_on"]], [True, True])

    def test_status_differing_between_sessions_is_reported_with_both_values(self):
        data = self.load(arch=[dict(unit(41, "in review"), updated=at(2))],
                         eng=[dict(unit(41, "fixing"), updated=at(1))])
        self.assertEqual(self.session_of(data, "arch")["problems"], [
            f"#41: the sessions record different statuses: arch/41.json has 'in review' (updated {at(2)}) and "
            f"eng/41.json has 'fixing' (updated {at(1)}); reconcile as references/ledger.md, \"Reconciling\", says"])
        self.assertEqual(self.session_of(data, "eng")["problems"], [])

    def test_open_entry_differing_from_an_archived_counterpart_is_reported(self):
        data = self.load(arch=[unit(41, "merged")], eng_archived=[dict(entry(41), updated=at(1))])
        self.assertEqual(len(self.session_of(data, "arch")["problems"]), 1)
        self.assertIn("eng/archive/41.json has 'cleaned up'", self.session_of(data, "arch")["problems"][0])

    def test_same_status_in_both_sessions_is_not_reported(self):
        data = self.load(arch=[unit(41, "integrated")], eng=[unit(41, "integrated")])
        self.assertEqual([s["problems"] for s in data["sessions"]], [[], []])

    def test_integrated_unit_is_open_work(self):
        found = L.activity(dict(session(), role="engineer", updated=at(1)), [dict(unit(7, "integrated"), updated=at(1))],
                           [], [], NOW)
        self.assertTrue(found["stale"])


READY_NOT_QUEUED = ("approved and ready, with every returned item fixed and every dependency met, but not in "
                    "the merge queue (`queue_entered` is null); it boards now, as references/engineer.md, "
                    "\"Merge train\", says")


class ApprovedNotQueued(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="ledger-test.", dir="/tmp")
        self.root = pathlib.Path(self.tmp.name) / "p"

    def tearDown(self):
        self.tmp.cleanup()

    def problems(self, **entries):
        data = L.load(dependency_project(self.root, **entries), NOW)
        return {s["dir"]: s["problems"] for s in data["sessions"]}

    def test_approved_unit_outside_the_queue_is_reported_once_on_the_engineer(self):
        fixed = [{"name": "typo in help text", "state": "fixed"}]
        found = self.problems(arch=[unit(41, "approved", returned_items=fixed)],
                              eng=[unit(41, "approved", returned_items=fixed)])
        self.assertEqual(found, {"arch": [], "eng": [f"eng/41.json: {READY_NOT_QUEUED}"]})

    def test_approved_unit_only_the_architect_holds_is_reported_on_the_architect(self):
        self.assertEqual(self.problems(arch=[unit(41, "approved")]),
                         {"arch": [f"arch/41.json: {READY_NOT_QUEUED}"], "eng": []})

    def test_unit_in_the_queue_is_not_reported(self):
        found = self.problems(arch=[unit(41, "approved")],
                              eng=[unit(41, "on the train", queue_entered=at(1), blocked_on="train")])
        self.assertNotIn(READY_NOT_QUEUED, " ".join(found["arch"] + found["eng"]))

    def test_returned_item_not_fixed_holds_it_back(self):
        items = [{"name": "typo in help text", "state": "fixed"}, {"name": "stale comment", "state": "being fixed"}]
        self.assertEqual(self.problems(eng=[unit(41, "approved", returned_items=items)]), {"arch": [], "eng": []})

    def test_unmet_dependency_holds_it_back_and_a_met_one_does_not(self):
        waiting = unit(41, "approved", [(40, "merged", None)])
        self.assertEqual(self.problems(eng=[waiting, unit(40, "on the train", queue_entered=at(1))]),
                         {"arch": [], "eng": []})
        found = L.load(dependency_project(pathlib.Path(self.tmp.name) / "q", eng=[waiting, unit(40, "merged")]), NOW)
        self.assertEqual(next(s for s in found["sessions"] if s["dir"] == "eng")["problems"],
                         [f"eng/41.json: {READY_NOT_QUEUED}"])

    def test_unit_the_engineer_has_archived_is_not_reported(self):
        found = self.problems(arch=[unit(41, "approved")], eng_archived=[dict(entry(41), updated=at(1))])
        self.assertNotIn(READY_NOT_QUEUED, " ".join(found["arch"] + found["eng"]))


def local(issue):
    """How the page links an issue in local mode."""
    return f'<span class="mono" title=".workflow/issues/{issue}.md">#{issue}</span>'


def card(shown, issue, project="p"):
    start = shown.index(f'data-card="unit:{project}:{issue}"')
    return shown[start:shown.index("</details>", start)]


@unittest.skipUnless(NODE, "node is needed to run the page's script")
class DependenciesShown(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="ledger-test.", dir="/tmp")
        self.root = pathlib.Path(self.tmp.name) / "p"

    def tearDown(self):
        self.tmp.cleanup()

    def shown(self, eng, eng_archived=()):
        return render_page(L.load_all([dependency_project(self.root, eng=eng, eng_archived=eng_archived)], NOW))["main"]

    def chain(self):
        return [
            unit(311, "queued not started", [(240, "integrated", None), (217, "merged", "end-to-end tests")], [312],
                 "dependency"),
            unit(240, "integrated", [(200, "approved", None)], blocked_on="train",
                 waiting_for="Integration branch integration/main/storage waits for the storage seam review."),
            unit(217, "in review", blocked_on="architect", waiting_for="Review round 2 of tip 9f3c2ab."),
            unit(200, "on the train", blocked_on="train"),
            unit(312, "implementing"),
            unit(400, "implementing", blocked_on="user", waiting_for="Which retention period to use."),
        ]

    def test_card_shows_dependencies_with_their_state_and_the_landing_order(self):
        shown = card(self.shown(self.chain()), 311)
        self.assertIn(f'<span class="dep dep-met" title="now integrated">{local(240)} (integrated)</span>', shown)
        self.assertIn(f'<span class="dep dep-unmet" title="now in review">{local(217)} (merged, for end-to-end tests)'
                      '</span>', shown)
        self.assertIn(f'<span class="dep dep-unmet">lands after {local(312)}</span>', shown)
        self.assertIn('<span class="badge blocked">blocked on dependency</span>', shown)

    def test_card_shows_what_blocks_it_and_the_sentence_after_it(self):
        shown = card(self.shown(self.chain()), 217)
        badge = shown.index('<span class="badge blocked">blocked on architect</span>')
        self.assertLess(badge, shown.index('<div class="row small muted">Review round 2 of tip 9f3c2ab.</div>'))
        self.assertNotIn("Depends on", shown)

    def test_card_of_a_schema_5_entry_shows_its_waiting_for(self):
        old = dict(entry(7, status="implementing", version=5), waiting_for="unit review")
        shown = card(self.shown([old]), 7)
        self.assertIn('<span class="muted">Waiting for</span> unit review', shown)
        self.assertNotIn("blocked on", shown)

    def test_dependency_on_a_unit_no_ledger_holds_is_shown_unknown(self):
        shown = card(self.shown([unit(9, "queued not started", [(8, "merged", None)], blocked_on="dependency")]), 9)
        self.assertIn(f'<span class="dep dep-unknown" title="in no ledger read">{local(8)} (merged)</span>', shown)

    def test_summary_counts_open_units_by_what_blocks_them(self):
        shown = self.shown(self.chain() + [unit(50, "merged", blocked_on="train")])
        start = shown.index('id="blocked-summary"')
        summary = shown[start:shown.index("</div>", start)]
        self.assertIn("architect 1 · user 1 · train 2 · dependency 1", summary)
        self.assertIn("(1 not recorded as blocked)", summary)

    def test_integrated_unit_is_ready_to_land_not_done(self):
        shown = self.shown(self.chain())
        ready = shown[shown.index("Ready to land"):shown.index("Done, last")]
        self.assertIn('data-card="unit:p:240"', ready)
        self.assertNotIn("Units with an unknown status", shown)

    def test_tree_nests_chains_under_what_they_wait_on(self):
        shown = self.shown(self.chain())
        tree = shown[shown.index("<h2>Dependencies</h2>"):shown.index("<h2>Tasks</h2>")]
        top = tree[tree.index('<div class="card tree"><ul>') + len('<div class="card tree"><ul>'):]
        # The tops are the units that wait on no open unit: #200 and #217; #312 is only a landing order.
        self.assertTrue(top.lstrip().startswith('<li data-unit="p:200">'))
        self.assertNotIn('data-unit="p:312"', tree)
        self.assertNotIn('data-unit="p:400"', tree)
        under_200 = tree[tree.index('data-unit="p:200"'):tree.index('data-unit="p:217"')]
        self.assertIn('data-unit="p:240"', under_200)
        self.assertIn('data-unit="p:311"', under_200[under_200.index('data-unit="p:240"'):])
        self.assertIn('<span class="dep dep-met">approved</span>', under_200)
        # #311 waits on two units, so it appears under each, marked with the other.
        self.assertEqual(tree.count('data-unit="p:311"'), 2)
        under_217 = tree[tree.index('data-unit="p:217"'):]
        self.assertIn('data-unit="p:311"', under_217)
        self.assertIn(f'also under {local(240)}', under_217)
        self.assertIn('<span class="dep dep-unmet">merged, for end-to-end tests</span>', under_217)

    def test_units_in_a_cycle_are_still_shown(self):
        shown = self.shown([unit(1, depends_on=[(2, "merged", None)], blocked_on="dependency"),
                            unit(2, depends_on=[(1, "merged", None)], blocked_on="dependency")])
        tree = shown[shown.index("<h2>Dependencies</h2>"):shown.index("<h2>Tasks</h2>")]
        self.assertIn('data-unit="p:1"', tree)
        self.assertIn("in a dependency cycle", tree)

    def test_no_dependency_says_so(self):
        shown = self.shown([unit(7)])
        self.assertIn("No open unit waits on another.", shown)


def days_ago(days):
    """A ledger time the given number of days before NOW."""
    return at(24 * days)


def age(path, days):
    """Set a file's modification time to the given number of days before NOW."""
    moment = (NOW - datetime.timedelta(days=days)).timestamp()
    os.utime(path, (moment, moment))


class Window(unittest.TestCase):
    """What the dashboard reads from archive/: what ended within the window, and what open work needs."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="ledger-test.", dir="/tmp")
        self.root = pathlib.Path(self.tmp.name)
        self.ledgers = self.root / ".workflow" / "ledgers"
        for name, role in (("arch", "architect"), ("eng", "engineer")):
            (self.ledgers / name / "archive" / "history").mkdir(parents=True)
            self.write(name, "session.json", dict(session(), session=name, role=role, updated=at(0)))

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, name, path, data, days=None):
        target = self.ledgers / name / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(data))
        if days is not None:
            age(target, days)
        return target

    def archive(self, name, issue, days, **fields):
        """An archived entry last written the given number of days ago, its file as old as its `updated`."""
        self.write(name, f"archive/{issue}.json", dict(entry(issue), updated=days_ago(days), **fields), days)

    def session_data(self, data, name):
        return next(s for s in data["sessions"] if s["dir"] == name)

    def test_daily_history_files_are_read_and_checked(self):
        broken = {key: value for key, value in DECISION.items() if key != "chosen"}
        self.write("arch", "archive/history/2026-12-03.json",
                   history(5, decisions=[dict(DECISION, what="third")]))
        self.write("arch", "archive/history/2026-12-04.json", history(5, decisions=[broken]))
        arch = self.session_data(L.load(self.root, NOW), "arch")
        self.assertEqual(sorted(d["what"] for d in arch["history"]["decisions"]), ["third", "w"])
        self.assertEqual(arch["problems"], ["arch/archive/history/2026-12-04.json: `decisions[0]` lacks chosen"])

    def test_history_file_not_named_after_a_day_is_reported(self):
        self.write("arch", "archive/history/latest.json", history(5))
        self.write("arch", "archive/history/2026-13-01.json", history(5))
        problems = self.session_data(L.load(self.root, NOW), "arch")["problems"]
        self.assertEqual(problems, [
            "arch/archive/history/2026-13-01.json: not named <YYYY-MM-DD>.json after a day; "
            "rename it to the day it was written",
            "arch/archive/history/latest.json: not named <YYYY-MM-DD>.json after a day; "
            "rename it to the day it was written",
        ])

    def test_legacy_history_is_read_whole_and_reported(self):
        old = [dict(DECISION, time=days_ago(30 + n), what=f"old {n}") for n in range(15)]
        self.write("arch", "archive/history.json", history(4, [LEGACY_FOR_USER], old))
        arch = self.session_data(L.load(self.root, NOW), "arch")
        self.assertEqual(len(arch["history"]["decisions"]), 15)
        self.assertEqual(arch["problems"], [
            "arch/archive/history.json: the layout before daily files; split it into "
            "archive/history/<YYYY-MM-DD>.json by the day in each item's `time`, keeping the order, then delete it"])

    def test_old_archived_entries_are_left_out(self):
        for issue in range(100, 150):
            self.archive("eng", issue, 10)
        # Read again because its file changed recently, but last written by the session long ago.
        self.write("eng", "archive/150.json", dict(entry(150), updated=days_ago(10)), 1)
        # Left out unread: an old file is not checked again.
        self.write("eng", "archive/151.json", dict(entry(151), status="implementing", updated=days_ago(9)), 9)
        self.archive("eng", 160, 2)
        eng = self.session_data(L.load(self.root, NOW), "eng")
        self.assertEqual([e["issue"] for e in eng["archived"]], [160])
        self.assertEqual(eng["problems"], [])

    def test_counterparts_and_units_of_open_tasks_are_kept_however_old(self):
        self.write("arch", "10.json", dict(entry(10, status="implementing"), kind="task"))
        self.archive("eng", 11, 20, task=10)
        self.archive("eng", 12, 20, task=99)
        self.write("eng", "20.json", entry(20, status="implementing"))
        self.archive("arch", 20, 20)
        self.write("eng", "30.json", dict(entry(30, status="implementing"), task=31))
        self.archive("arch", 31, 20, kind="task")
        self.archive("arch", 32, 20, task=31)
        data = L.load(self.root, NOW)
        # 32 is a unit of the archived task 31, which the open unit 30 brings in.
        self.assertEqual([e["issue"] for e in self.session_data(data, "arch")["archived"]], [20, 31, 32])
        self.assertEqual([e["issue"] for e in self.session_data(data, "eng")["archived"]], [11])

    def test_decisions_are_filled_up_to_ten_from_older_days(self):
        self.write("arch", "session.json", dict(session(decisions=[DECISION, DECISION]), updated=at(0)))
        self.write("arch", "archive/history/2026-12-02.json", history(5, decisions=[DECISION]))
        for day in range(10, 20):
            name = (NOW - datetime.timedelta(days=day)).strftime("%Y-%m-%d")
            self.write("arch", f"archive/history/{name}.json",
                       history(5, decisions=[dict(DECISION, what=f"day {day}")] * 3))
        # Older than every file needed, so it is not read.
        self.write("arch", "archive/history/2026-01-01.json", {"broken": True})
        arch = self.session_data(L.load(self.root, NOW), "arch")
        whats = [d["what"] for d in arch["history"]["decisions"]]
        self.assertEqual(sorted(whats), sorted(["w"] + ["day 10"] * 3 + ["day 11"] * 3 + ["day 12"] * 3))
        self.assertEqual(arch["problems"], [])

    def test_history_within_the_window_is_read_whole(self):
        for day in range(0, 7):
            name = (NOW - datetime.timedelta(days=day)).strftime("%Y-%m-%d")
            self.write("arch", f"archive/history/{name}.json", history(5, decisions=[DECISION] * 4))
        self.write("arch", "archive/history/2026-11-01.json", history(5, decisions=[DECISION]))
        arch = self.session_data(L.load(self.root, NOW), "arch")
        self.assertEqual(len(arch["history"]["decisions"]), 28)

    def test_old_segments_are_left_out_and_metrics_stay_the_same(self):
        eng = self.ledgers / "eng"
        recent = segment("train/main/20261203-090000", "landed", at(30), at(29), [61],
                         [run(at(30), at(29, 20), "pass")], outcomes=[{"issue": 61, "outcome": "landed", "why": "p"}])
        week = segment("train/main/20261129-090000", "landed", days_ago(5.1), days_ago(5), [62, 63],
                       [run(days_ago(5.1), days_ago(5.05), "pass")],
                       [{"test": "U", "kind": "known intermittent", "evidence": "e", "issue": None}],
                       [{"issue": 62, "outcome": "landed", "why": "p"}, {"issue": 63, "outcome": "landed", "why": "p"}])
        old = [segment(f"train/main/202611{day:02d}-090000", "landed", days_ago(day + 0.1), days_ago(day), [70 + day],
                       [run(days_ago(day + 0.1), days_ago(day), "pass")],
                       outcomes=[{"issue": 70 + day, "outcome": "landed", "why": "p"}]) for day in range(8, 20)]
        self.write("eng", f"archive/train/{file_name(recent['train_branch'])}", recent, 1)
        self.write("eng", f"archive/train/{file_name(week['train_branch'])}", week, 5)
        for data in old:
            self.write("eng", f"archive/train/{file_name(data['train_branch'])}", data, 10)
        self.write("eng", "archive/breaks/main__a.json", breakage(days_ago(3), days_ago(2)), 2)
        self.write("eng", "archive/breaks/main__b.json", breakage(days_ago(12), days_ago(11)), 11)
        self.archive("eng", 61, 1, queue_entered=at(32))
        self.archive("eng", 62, 4.9, queue_entered=days_ago(5.6))
        # Written before its segment ended, so only the landing in a segment read brings it in.
        self.archive("eng", 63, 9, queue_entered=days_ago(5.5))
        for day in range(8, 20):
            self.archive("eng", 70 + day, day, queue_entered=days_ago(day + 0.5))

        data = L.load(self.root, NOW)
        train = data["trains"]["targets"]["main"]
        self.assertEqual([s["train_branch"] for s in train["recent"]], [recent["train_branch"], week["train_branch"]])
        self.assertEqual([b["since"] for b in self.session_data(data, "eng")["breaks"]], [days_ago(3)])

        every = [json.loads(p.read_text()) for p in sorted((eng / "archive" / "train").glob("*.json"))]
        breaks = [json.loads(p.read_text()) for p in sorted((eng / "archive" / "breaks").glob("*.json"))]
        queued = {e["issue"]: e["queue_entered"] for e in
                  (json.loads(p.read_text()) for p in (eng / "archive").glob("*.json"))}
        expected = {name: L.metrics(every, breaks, queued, NOW, span) for name, span in L.WINDOWS.items()}
        self.assertEqual(train["metrics"], expected)
        self.assertEqual(train["metrics"]["7d"]["units_landed"], 3)
        self.assertEqual(train["metrics"]["7d"]["queue_to_land"]["count"], 3)

    def test_data_stays_small_however_long_the_project_runs(self):
        big = dict(DECISION, context="c" * 300, problem="p" * 300, why="y" * 300)
        for issue in range(1000, 1300):
            self.archive("arch" if issue % 2 else "eng", issue, 10 + issue % 30,
                         waiting_for="w" * 200, plan=f".workflow/plans/{issue}.md")
        for day in range(8, 38):
            name = (NOW - datetime.timedelta(days=day)).strftime("%Y-%m-%d")
            self.write("arch", f"archive/history/{name}.json", history(5, decisions=[big] * 10), day)
        self.archive("eng", 1400, 1)
        data = L.load_all([self.root], NOW)
        self.assertEqual([e["issue"] for s in data["sessions"] for e in s["archived"]], [1400])
        self.assertEqual(len(self.session_data(data, "arch")["history"]["decisions"]), 10)
        self.assertLess(len(json.dumps(data, ensure_ascii=False)), 20_000)


@unittest.skipUnless(NODE, "node is needed to run the page's script")
class WindowShown(unittest.TestCase):
    def test_page_says_what_it_leaves_out(self):
        with tempfile.TemporaryDirectory(prefix="ledger-test.", dir="/tmp") as base:
            root = make_project(pathlib.Path(base) / "app")
            shown = render_page(L.load_all([root], NOW))["main"]
        for section in ("Units", "Tasks", "Decisions"):
            start = shown.index(f"<h2>{section}</h2>")
            self.assertIn("last 7 days", shown[start:shown.index("<h2>", start + 1)], section)


@unittest.skipUnless(NODE, "node is needed to run the page's script")
class SessionsShown(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="ledger-test.", dir="/tmp")
        self.root = pathlib.Path(self.tmp.name) / "p"
        ledgers = self.root / ".workflow" / "ledgers"
        for name, hours in (("recent", 2), ("gone", 30)):
            (ledgers / name).mkdir(parents=True)
            (ledgers / name / "session.json").write_text(json.dumps(dict(session(), session=name, updated=at(hours))))

    def tearDown(self):
        self.tmp.cleanup()

    def test_only_sessions_active_within_a_day_are_listed(self):
        shown = render_page(L.load_all([self.root], NOW))["main"]
        sessions = shown[shown.index("<h2>Sessions</h2>"):]
        self.assertIn(">recent<", sessions)
        self.assertNotIn(">gone<", sessions)
        self.assertIn("1 session inactive for over a day not shown", sessions)


if __name__ == "__main__":
    unittest.main()
