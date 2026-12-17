"""Tests for develop-workflow's dashboard script: the ledger format checks, the merge trains and the page."""

import contextlib
import datetime
import errno
import http.server
import importlib.util
import json
import os
import pathlib
import re
import shutil
import socket
import socketserver
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
import urllib.parse
import warnings
from typing import Any
from unittest import mock

sys.dont_write_bytecode = True
SCRIPT = pathlib.Path(__file__).resolve().parents[2] / "skills" / "develop-workflow" / "scripts" / "ledger_dashboard.py"
_spec = importlib.util.spec_from_file_location("ledger_dashboard", SCRIPT)
if _spec is None or _spec.loader is None:
    raise ImportError(f"cannot load {SCRIPT}")
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)

# The stand-in merge-train tools listen on 127.0.0.1; a proxy set up on the machine must not get their calls.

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
        "repository": "org/p", "for_user": list(for_user), "decisions": list(decisions),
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
        self.assertEqual(problems, ['s: written at schema 5; move it to schema 7 as references/ledger.md, '
                                    '"Moving from earlier schemas", says'])

    def test_unknown_schema_is_reported(self):
        problems = L.check(session(version=8), L.SESSION_FIELDS, "s")
        self.assertEqual(problems, ["s: field `schema_version` has the value 8, which is not allowed"])

    def test_null_repository_is_reported(self):
        problems = L.check(dict(session(), repository=None), L.SESSION_FIELDS, "s")
        self.assertEqual(problems, ["s: field `repository` has the wrong type"])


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
    def test_archive_keeps_schema_3_while_open_files_need_7(self):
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


def entry(issue, queue_entered=None, segment_id=None, status="cleaned up", version=L.SCHEMA_VERSION):
    data = {
        "schema_version": version, "kind": "unit", "name": f"unit {issue}", "issue": issue, "task": None,
        "landing": "train", "plan": None, "plan_status": "dispatched", "plan_waits_for": None,
        "dispatcher": "arch", "engineer": "eng", "branch": f"feature/{issue}-x", "pull_request": None,
        "tip": None, "status": status, "status_inferred": False,
        "depends_on": [], "lands_after": [], "blocked_on": None, "waiting_for": None,
        "owed_by_me": [], "owed_to_me": [], "returned_items": [],
        "queue_entered": queue_entered, "segment_id": segment_id,
        "segment_branch": f"train/main/{segment_id}" if segment_id else None, "updated": at(0),
    }
    if version < 7:
        del data["segment_id"], data["segment_branch"]
        data.update(mode="hosted", segment=None)
    if version < 6:
        del data["depends_on"], data["lands_after"], data["blocked_on"]
    if version < 5:
        del data["queue_entered"], data["segment"]
    return data


class EntryFields(unittest.TestCase):
    def test_entry_on_the_train_passes(self):
        self.assertEqual(L.check(entry(7, at(1), 41, "on the train"), L.ENTRY_FIELDS, "e"), [])

    def test_open_entry_without_segment_fields_is_reported(self):
        data = entry(7)
        del data["segment_id"], data["segment_branch"]
        self.assertEqual(L.check(data, L.ENTRY_FIELDS, "e"),
                         ["e: field `segment_id` is missing", "e: field `segment_branch` is missing"])

    def test_wrong_types_in_the_segment_fields_are_reported(self):
        data = dict(entry(7, at(1), status="on the train"), segment_id="41", segment_branch=41)
        self.assertEqual(L.check(data, L.ENTRY_FIELDS, "e"),
                         ["e: field `segment_id` has the wrong type", "e: field `segment_branch` has the wrong type"])

    def test_fields_dropped_at_schema_7_are_reported(self):
        data = dict(entry(7), mode="hosted", segment="train/main/1")
        self.assertEqual(L.check(data, L.entry_fields(data), "e"),
                         ["e: unknown field `mode`", "e: unknown field `segment`"])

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
                           NOW)
        self.assertEqual((found["quiet_for"], found["stale"], found["inactive"]), (20 * 60, False, False))

    def test_engineer_quiet_past_its_limit_with_open_work_is_stale(self):
        work = dict(entry(7, status="on the train"), updated=at(0, 40))
        found = L.activity(self.info("engineer", at(0, 50)), [work], NOW)
        self.assertEqual((found["last_write"], found["quiet_for"], found["stale"]), (at(0, 40), 40 * 60, True))

    def test_architect_has_a_longer_limit(self):
        found = L.activity(self.info("architect", at(2, 50)), [dict(entry(7, status="in review"), updated=at(2, 50))], NOW)
        self.assertFalse(found["stale"])
        found = L.activity(self.info("architect", at(3, 10)), [dict(entry(7, status="in review"), updated=at(3, 10))], NOW)
        self.assertTrue(found["stale"])

    def test_session_without_open_work_is_not_stale(self):
        found = L.activity(self.info("engineer", at(2)), [], NOW)
        self.assertEqual((found["stale"], found["inactive"]), (False, False))

    def test_session_quiet_for_over_a_day_is_inactive_not_stale(self):
        found = L.activity(self.info("engineer", at(30)), [dict(entry(7, status="implementing"), updated=at(30))],
                           NOW)
        self.assertEqual((found["stale"], found["inactive"]), (False, True))

    def test_time_in_the_future_is_not_taken_as_the_last_write(self):
        work = dict(entry(7, status="implementing"), updated=at(0, 40))
        found = L.activity(self.info("engineer", at(-1)), [work], NOW)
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
    def sessions(self, entries=()):
        return [{"dir": "eng", "entries": list(entries)}]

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

    def test_train_branches_are_not_judged_without_the_open_segments(self):
        # The second one would read as a work branch of issue #2 but for its prefix.
        branches = ["train/main/20261204-010000", "train/2-stable/20261204-010000"]
        found = L.remote_leftovers(self.sessions(), self.remote(branches, [(150, branches[0]), (151, branches[1])]))
        self.assertEqual(found, [])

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

            def remote():
                asked.append("eng")
                return self.remote(["task/127-split"])

            data = L.load(pathlib.Path(root), NOW, remote=remote)
            self.assertEqual((asked, data["remote"]), (["eng"], [
                "origin/task/127-split: unit #127 is cleaned up; delete the branch once its content is on the target branch"]))
            self.assertEqual(L.load(pathlib.Path(root), NOW)["remote"], [])

    def gh(self, root, script):
        """Put a stand-in for gh, running this shell script, first on PATH for the rest of the test."""
        (root / "bin").mkdir(exist_ok=True)
        (root / "bin" / "gh").write_text(f"#!/bin/sh\n{script}\n")
        (root / "bin" / "gh").chmod(0o755)
        patch = mock.patch.dict(os.environ, PATH=f"{root / 'bin'}{os.pathsep}{os.environ['PATH']}")
        patch.start()
        self.addCleanup(patch.stop)

    def test_remote_state_lists_branches_and_pull_requests(self):
        with tempfile.TemporaryDirectory(prefix="ledger-test.", dir="/tmp") as root:
            origin, work = pathlib.Path(root) / "origin.git", pathlib.Path(root) / "work"
            git = ["git", "-c", "user.name=t", "-c", "user.email=t@example.com"]
            subprocess.run(["git", "init", "-q", "--bare", str(origin)], check=True)
            subprocess.run(["git", "init", "-q", "-b", "main", str(work)], check=True)
            subprocess.run(git + ["-C", str(work), "commit", "-q", "--allow-empty", "-m", "x"], check=True)
            subprocess.run(["git", "-C", str(work), "remote", "add", "origin", str(origin)], check=True)
            subprocess.run(["git", "-C", str(work), "push", "-q", "origin", "main", "main:probe/80-fix"], check=True)
            self.gh(pathlib.Path(root), """echo '[{"number": 146, "headRefName": "probe/80-fix"}]'""")
            self.assertEqual(L.remote_state(work), {
                "branches": ["main", "probe/80-fix"], "pull_requests": [{"number": 146, "head": "probe/80-fix"}],
                "segments": None, "errors": []})
            self.gh(pathlib.Path(root), "echo 'not logged in' >&2; exit 4")
            self.assertEqual(L.remote_state(work), {"branches": ["main", "probe/80-fix"], "pull_requests": [],
                                                    "segments": None, "errors": ["gh pr list failed: not logged in"]})
            self.assertIsNone(L.remote_state(pathlib.Path(root)))


TRAIN_API = "/api/v1/trains"


def utc(hours_ago, minutes=0):
    """A time of the merge-train tool the given number of hours before NOW."""
    moment = NOW - datetime.timedelta(hours=hours_ago, minutes=minutes)
    return moment.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def segment(segment_id, state="checking", **fields):
    """An open segment in a `train.status` reply."""
    return dict({
        "segment_id": segment_id, "kind": "segment", "branch": f"train/main/{segment_id}", "base": "b" * 40,
        "head": "a" * 40, "state": state, "check_pr": 100 + segment_id, "tag": "61", "requested_by": "eng",
        "accepted_at": utc(1), "blocked_by": "none", "blocked_detail": None, "failure": None,
    }, **fields)


def failed_check(name, tests=(), log_url=None):
    return {"check": name, "app_id": 15368, "source": "check_run", "run_id": 902, "job": name, "tests": list(tests),
            "conclusion": "failure", "state": None, "log_url": log_url, "target_url": None}


def train_status(segments=(), broken=None, paused=False, target="main"):
    return {"target": target, "target_head": "8" * 40, "next_base": "8" * 40, "segments": list(segments),
            "resources": {}, "broken": broken, "paused": paused, "observed_at": utc(0), "cursor": 1842}


def train_report(landed=(), voided=(), breakages=(), checks=None, rates=None, jobs=(), **fields):
    """A `train.report` reply; landed holds (segment, hours ago), voided (segment, hours ago, reason, detail)."""
    return dict({
        "target": "main", "from": utc(24), "to": utc(0),
        "landed": [{"segment_id": s, "base": "b" * 40, "head": "a" * 40, "landed_at": utc(hours), "duration_seconds": 5400}
                   for s, hours in landed],
        "voided": [{"segment_id": s, "reason": reason, "reason_detail": detail, "voided_at": utc(hours)}
                   for s, hours, reason, detail in voided],
        "checks": checks or {"runs": 0, "passed": 0, "failed": 0, "median_run_seconds": 0},
        "rates": rates or {"first_pass_numerator": 0, "first_pass_denominator": 0, "median_time_to_land_seconds": 0},
        "breakages": list(breakages), "retries": 0, "urgent_inserts": 0,
        "has_more": {"landed": False, "voided": False, "breakages": False},
        "performance": {"histograms": [], "jobs": list(jobs)},
    }, **fields)


def train_config(*targets):
    return {"default_target": targets[0], "allowed_targets": ["*"],
            "targets": [{"name": name, "source": "implicit"} for name in targets]}


def train_replies(status=None, day=None, week=None, target="main"):
    """The replies of a merge-train tool that holds one target branch."""
    day = day or train_report()
    path = "/" + target.replace("/", "~")
    return {"/config": train_config(target), f"{path}/status": status or train_status(target=target),
            f"{path}/report": lambda since: (week or day) if since < utc(24) else day}


class TrainTool:
    """A stand-in for a project's merge-train tool, on a port the system picks.

    replies maps each path under TRAIN_API to its JSON reply, to the (status, detail) of a problem
    document, to bytes sent as they are, or to a function that makes the reply from `since`.
    """

    def __init__(self, replies):
        self.asked = asked = []

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                asked.append(self.path.removeprefix(TRAIN_API))
                url = urllib.parse.urlsplit(asked[-1])
                reply, status, kind = replies.get(url.path, (404, "no such path")), 200, "application/json"
                if callable(reply):
                    reply = reply(urllib.parse.parse_qs(url.query)["since"][0])
                if isinstance(reply, bytes):
                    self.wfile.write(reply)
                    return
                if isinstance(reply, tuple):
                    status, kind = reply[0], "application/problem+json"
                    reply = {"type": "urn:merge-train:error", "title": "t", "status": status, "detail": reply[1]}
                self.send_response(status)
                self.send_header("Content-Type", kind)
                self.end_headers()
                self.wfile.write(json.dumps(reply).encode("utf-8"))

            def log_message(self, format, *args):
                pass

        self.server = socketserver.TCPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.server.server_address[1]}/mcp/train"
        self.thread = threading.Thread(target=self.server.serve_forever, kwargs={"poll_interval": 0.01})
        self.thread.start()

    def close(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()


def register(root, url):
    """Register a merge-train tool in a project the way its `setup` does."""
    (root / ".mcp.json").write_text(json.dumps({"mcpServers": {"merge-train": {"type": "http", "url": url}}}))


def unused_url():
    """The address of a merge-train tool that is not running."""
    with socket.create_server(("127.0.0.1", 0)) as held:
        return f"http://127.0.0.1:{held.getsockname()[1]}/mcp/train"


REFUSED = os.strerror(errno.ECONNREFUSED)


class TrainCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="ledger-test.", dir="/tmp")
        self.base = pathlib.Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def tool(self, root, replies):
        """A running merge-train tool registered in the project at root."""
        tool = TrainTool(replies)
        self.addCleanup(tool.close)
        register(root, tool.url)
        return tool


class Trains(TrainCase):
    def setUp(self):
        super().setUp()
        self.root = self.base / "p"
        self.eng = self.root / ".workflow" / "ledgers" / "eng"
        self.eng.mkdir(parents=True)
        (self.eng / "session.json").write_text(json.dumps(dict(session(), session="eng", role="engineer")))

    def write(self, *entries):
        for data in entries:
            (self.eng / f"{data['issue']}.json").write_text(json.dumps(data))

    def load(self):
        return L.load(self.root, NOW)

    def test_status_and_reports_are_read_from_the_tool(self):
        status = train_status([segment(41, "passed"), segment(42)])
        day, week = train_report(landed=[(40, 2)]), train_report(landed=[(40, 2), (30, 72)])
        tool = self.tool(self.root, train_replies(status, day, week))
        data = self.load()
        self.assertEqual(data["trains"]["targets"],
                         {"main": {"status": status, "error": None, "reports": {"24h": day, "7d": week}}})
        self.assertIsNone(data["merge_train_error"])
        self.assertEqual(tool.asked, ["/config", "/main/status", "/main/report?since=2026-12-03T04%3A00%3A00Z",
                                      "/main/report?since=2026-11-27T04%3A00%3A00Z"])

    def test_every_target_of_the_tool_is_read(self):
        tool = self.tool(self.root, train_replies() | train_replies(target="integ/release-1") | {
            "/config": train_config("main", "integ/release-1")})
        targets = self.load()["trains"]["targets"]
        self.assertEqual([(name, t["status"]["target"]) for name, t in targets.items()],
                         [("main", "main"), ("integ/release-1", "integ/release-1")])
        self.assertIn("/integ~release-1/status", tool.asked)

    def test_tool_is_found_by_the_path_its_url_ends_in(self):
        other, tool = TrainTool(train_replies()), self.tool(self.root, train_replies())
        self.addCleanup(other.close)
        (self.root / ".mcp.json").write_text(json.dumps({"mcpServers": {
            "merge-train": {"type": "http", "url": other.url.replace("/mcp/train", "/mcp")},
            "local": {"command": "some-server", "args": []},
            "queue-of-p": {"type": "http", "url": tool.url},
        }}))
        self.assertEqual(list(self.load()["trains"]["targets"]), ["main"])
        self.assertEqual((len(tool.asked), other.asked), (4, []))

    def test_project_without_the_tool_has_no_train(self):
        self.write(entry(7, status="implementing"))
        for text in (None, "{}", "[]", "not JSON", '{"mcpServers": []}', '{"mcpServers": {"x": null}}',
                     '{"mcpServers": {"x": {"type": "http", "url": "http://127.0.0.1:9/mcp"}}}'):
            with self.subTest(text):
                if text is not None:
                    (self.root / ".mcp.json").write_text(text)
                data = self.load()
                self.assertEqual(data["trains"]["targets"], {})
                self.assertEqual([e["issue"] for e in data["sessions"][0]["entries"]], [7])

    def test_tool_not_running_is_reported(self):
        self.write(entry(7, status="implementing"))
        register(self.root, unused_url())
        data = self.load()
        self.assertEqual(data["trains"]["targets"], {})
        self.assertRegex(data["merge_train_error"], f"^/config: .*{REFUSED}")
        self.assertEqual([e["issue"] for e in data["sessions"][0]["entries"]], [7])

    def test_tool_that_does_not_answer_is_given_up_on(self):
        with socket.create_server(("127.0.0.1", 0)) as silent:
            register(self.root, f"http://127.0.0.1:{silent.getsockname()[1]}/mcp/train")
            with mock.patch.object(L, "TRAIN_HTTP_TIMEOUT", 0.1):
                data = self.load()
        self.assertEqual(data["merge_train_error"], "/config: timed out")

    def test_error_answer_is_reported_with_its_detail(self):
        self.tool(self.root, {"/config": (503, "database is locked")})
        data = self.load()
        self.assertEqual((data["trains"]["targets"], data["merge_train_error"]),
                         ({}, "/config: 503 database is locked"))

    def test_answer_that_is_not_json_is_reported(self):
        self.tool(self.root, {"/config": b"HTTP/1.0 200 OK\r\n\r\n<html></html>"})
        data = self.load()
        self.assertEqual(data["trains"]["targets"], {})
        self.assertRegex(data["merge_train_error"], "^/config: ")

    def test_failed_call_leaves_the_rest_of_the_train(self):
        replies = train_replies() | train_replies(target="gone") | {
            "/config": train_config("main", "gone"), "/gone/status": (404, "target branch does not exist"),
            "/main/report": lambda since: train_report() if since == utc(24) else (400, "since is too early")}
        self.tool(self.root, replies)
        data = self.load()
        main, gone = data["trains"]["targets"]["main"], data["trains"]["targets"]["gone"]
        self.assertIsNone(data["merge_train_error"])
        self.assertEqual((main["error"], main["status"]), (None, train_status()))
        self.assertEqual(main["reports"], {"24h": train_report(), "7d": {"error": "/main/report: 400 since is too early"}})
        self.assertEqual((gone["error"], gone["status"]), ("/gone/status: 404 target branch does not exist", None))
        self.assertEqual(gone["reports"], {"24h": train_report(), "7d": train_report()})

    def test_reply_of_a_failed_call_is_closed(self):
        self.tool(self.root, {"/config": (503, "database is locked")})
        close = urllib.error.HTTPError.close
        with mock.patch.object(urllib.error.HTTPError, "close", autospec=True, side_effect=close) as closed:
            self.load()
        closed.assert_called()

    def test_answer_that_is_not_http_is_reported(self):
        self.tool(self.root, {"/config": b"SSH-2.0-OpenSSH_9.9\r\n"})
        self.assertRegex(self.load()["merge_train_error"], "^/config: ")

    def test_answer_that_is_not_an_object_is_reported(self):
        self.tool(self.root, {"/config": [1]})
        self.assertRegex(self.load()["merge_train_error"], "^/config: ")

    def test_approved_units_wait_to_be_submitted(self):
        self.write(entry(80, at(1), 41, "on the train"), entry(85, status="approved"),
                   dict(entry(86, status="approved"), landing="platform"), entry(87, status="in review"))
        self.assertEqual([(w["issue"], w["session"]) for w in self.load()["trains"]["waiting"]], [(85, "eng")])

    def test_integration_group_on_the_train_keeps_integrated(self):
        # Its units keep `integrated` while their integration branch is in the queue.
        self.write(*(dict(entry(issue, at(1), 41, "integrated"), blocked_on="train") for issue in (240, 241)),
                   unit(311, depends_on=[(240, "integrated", None)]))
        data = self.load()
        self.assertEqual(data["trains"]["waiting"], [])
        self.assertEqual(data["sessions"][0]["problems"], [])
        self.assertEqual([d["met"] for d in data["sessions"][0]["entries"][2]["_depends_on"]], [True])

    def test_unit_both_sessions_hold_is_judged_from_the_engineer(self):
        arch = self.root / ".workflow" / "ledgers" / "arch"
        arch.mkdir()
        (arch / "session.json").write_text(json.dumps(dict(session(), session="arch", role="architect")))
        for issue in (80, 85):
            (arch / f"{issue}.json").write_text(json.dumps(entry(issue, status="approved")))
        self.write(entry(80, at(1), 41, "on the train"), entry(85, status="approved"))
        self.assertEqual([(w["issue"], w["session"]) for w in self.load()["trains"]["waiting"]], [(85, "eng")])

    def test_tool_is_reached_without_the_configured_proxy(self):
        self.tool(self.root, train_replies())
        # urlopen keeps the proxies of its first call, so the cached opener is put aside.
        with mock.patch.dict(os.environ, http_proxy=unused_url(), no_proxy=""), \
                mock.patch.object(urllib.request, "_opener", None):
            data = self.load()
        self.assertEqual((list(data["trains"]["targets"]), data["merge_train_error"]), (["main"], None))

    def run_trains_option(self):
        return subprocess.run([sys.executable, "-B", str(SCRIPT), str(self.root), "--trains"],
                              capture_output=True, text=True, check=True)

    def test_trains_option_prints_the_train_data(self):
        status, report = train_status([segment(41)]), train_report(landed=[(40, 2)])
        self.tool(self.root, train_replies(status, report))
        printed = json.loads(self.run_trains_option().stdout)
        self.assertEqual(printed["targets"], [{"status": status, "error": None, "reports": {"24h": report, "7d": report},
                                               "project": "p", "target": "main"}])
        self.assertEqual(printed["waiting"], [])

    def test_trains_option_tells_that_the_tool_is_not_running(self):
        register(self.root, unused_url())
        result = self.run_trains_option()
        self.assertIn(REFUSED, result.stdout + result.stderr)


class TrainLeftovers(TrainCase):
    """Train branches on the remote that no open segment has; the tool deletes a branch only when its segment lands."""

    ENDED = "train/main/20261204T010000"  # three hours before NOW
    OPEN = "train/main/20261204T011500"

    def setUp(self):
        super().setUp()
        self.root = self.base / "p"
        self.root.mkdir()
        self.replies = train_replies(train_status([segment(41, branch=self.OPEN)]))

    def problem(self, branch):
        return (f"origin/{branch}: no open segment of the merge train has it; the engineer deletes it as "
                "references/engineer.md, \"Periodic report\", says")

    def left_over(self, *branches, segments: Any = (OPEN,), pull_requests=()):
        """What load reports for a remote with these branches, listed while segments were open."""
        listing = {"branches": ["main", *branches], "errors": [], "segments": segments,
                   "pull_requests": [{"number": n, "head": h} for n, h in pull_requests]}
        return L.load(self.root, NOW, remote=lambda: listing)["remote"]

    def test_branch_of_no_open_segment_is_left_over(self):
        self.tool(self.root, self.replies)
        # The check request of a segment is the tool's to close.
        self.assertEqual(self.left_over(self.ENDED, self.OPEN, pull_requests=[(150, self.ENDED)]),
                         [self.problem(self.ENDED)])

    def test_open_segments_of_every_target_are_spared(self):
        other = "train/integ/release-1/20261204T010000"
        self.tool(self.root, self.replies | train_replies(
            train_status([segment(42, branch=other)], target="integ/release-1"), target="integ/release-1") | {
            "/config": train_config("main", "integ/release-1")})
        self.assertEqual(self.left_over(self.ENDED, other), [self.problem(self.ENDED)])

    def test_branch_built_within_the_hour_may_still_be_submitted(self):
        self.tool(self.root, self.replies)
        for name in ("20261204T030001", "20261204-030001", "20261204T030001Z", "20261204T030001-61"):
            with self.subTest(name):
                self.assertEqual(self.left_over(self.ENDED, f"train/main/{name}"), [self.problem(self.ENDED)])
        self.assertEqual(self.left_over("train/main/20261204T030000"), [self.problem("train/main/20261204T030000")])

    def test_branch_whose_name_holds_no_time_is_judged_by_the_segments_alone(self):
        self.replies["/main/status"] = train_status([segment(41, branch="train/main/unit-61")])
        self.tool(self.root, self.replies)
        for name in ("unit-62", "20269999T010000"):
            with self.subTest(name):
                self.assertEqual(self.left_over("train/main/unit-61", f"train/main/{name}"),
                                 [self.problem(f"train/main/{name}")])

    def test_no_train_branch_is_judged_where_the_segments_cannot_all_be_read(self):
        tool = self.tool(self.root, self.replies)
        self.assertEqual(self.left_over(self.ENDED), [self.problem(self.ENDED)])
        self.assertEqual(self.left_over(self.ENDED, segments=None), [])
        complete = dict(self.replies)
        for broken in ({"/config": (503, "database is locked")}, {"/config": {"targets": None}},
                       {"/main/status": (503, "database is locked")}, {"/main/status": {"target": "main"}},
                       {"/main/status": train_status([segment(41, branch=None)])},
                       {"/config": train_config("main", "held"), "/held/status": (503, "database is locked")}):
            with self.subTest(broken):
                self.replies.clear()
                self.replies.update(complete | broken)
                self.assertEqual(self.left_over(self.ENDED, "probe/80-x"), [
                    "origin/probe/80-x: no open entry has issue #80; "
                    "delete the branch once its content is on the target branch"])
        self.assertIn("/held/status", tool.asked)

    def test_target_that_is_gone_holds_no_open_segment(self):
        # The tool voids a target's segments when its branch is deleted, and keeps the target in its configuration.
        gone = "train/integ/release-1/20261204T010000"
        self.tool(self.root, self.replies | {"/config": train_config("main", "integ/release-1"),
                                             "/integ~release-1/status": (404, "target is not registered or is invalid")})
        self.assertEqual(L.open_segments(self.root), {self.OPEN})
        self.assertEqual(self.left_over(self.ENDED, self.OPEN, gone), [self.problem(self.ENDED), self.problem(gone)])

    def test_segment_that_ends_after_the_listing_is_judged_at_the_next_one(self):
        # A landed segment's branch is gone from the remote but not yet from the listing the page keeps.
        self.tool(self.root, self.replies)
        branches = ["main", self.ENDED, self.OPEN]

        def run(command, **_):
            listed = "".join(f"{'a' * 40}\trefs/heads/{branch}\n" for branch in branches)
            return subprocess.CompletedProcess(
                command, 0, {"remote": "origin\n", "ls-remote": listed, "pr": "[]"}[command[1]], "")

        cache = L.RemoteCache(self.root)
        with mock.patch.object(subprocess, "run", run):
            self.assertEqual(L.load(self.root, NOW, cache)["remote"], [self.problem(self.ENDED)])
            self.replies["/main/status"] = train_status()
            self.assertEqual(L.load(self.root, NOW, cache)["remote"], [self.problem(self.ENDED)])
            cache.when -= L.REMOTE_EVERY
            self.assertEqual(L.load(self.root, NOW, cache)["remote"],
                             [self.problem(self.ENDED), self.problem(self.OPEN)])

    def test_project_without_the_tool_has_its_train_branches_ignored(self):
        self.assertEqual(self.left_over(self.ENDED, segments=None), [])


def make_project(root, issue=116):
    """A project with an architect and an engineer; the unit `issue` is on the train and has a question for the user."""
    ledgers = root / ".workflow" / "ledgers"
    for name, role in (("arch", "architect"), ("eng", "engineer")):
        (ledgers / name).mkdir(parents=True)
        info = dict(session(), session=name, role=role, repository=f"org/{root.name}", updated=at(0))
        held = entry(issue, at(1), 41, "on the train")
        if role == "architect":
            info["for_user"] = [dict(FOR_USER, issue=issue, what=f"Deploy {root.name}?")]
            info["decisions"] = [dict(DECISION, issue=issue, what=f"Chose for {root.name}")]
            held = entry(issue, status="on the train")
        (ledgers / name / "session.json").write_text(json.dumps(info))
        (ledgers / name / f"{issue}.json").write_text(json.dumps(dict(held, name=f"unit of {root.name}")))
    return root


class Projects(TrainCase):
    def roots(self, *names):
        return [make_project(self.base / name) for name in names]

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
        app, deploy = self.roots("app", "deploy")
        data = L.load_all([app, deploy], NOW)
        self.assertEqual([(p["label"], p["repository"]) for p in data["projects"]],
                         [("app", "org/app"), ("deploy", "org/deploy")])

    def test_trains_of_the_same_target_stay_apart(self):
        app, deploy = self.roots("app", "deploy")
        for root, segment_id in ((app, 41), (deploy, 7)):
            self.tool(root, train_replies(train_status([segment(segment_id)]), train_report(landed=[(segment_id - 1, 2)])))
        targets = L.load_all([app, deploy], NOW)["trains"]["targets"]
        self.assertEqual([(t["project"], t["target"], t["status"]["segments"][0]["segment_id"],
                           t["reports"]["24h"]["landed"][0]["segment_id"]) for t in targets],
                         [("app", "main", 41, 40), ("deploy", "main", 7, 6)])

    def test_tool_not_running_is_reported_for_its_project_only(self):
        app, deploy, docs = self.roots("app", "deploy", "docs")
        register(app, unused_url())
        self.tool(deploy, train_replies())
        data = L.load_all([app, deploy, docs], NOW)
        self.assertEqual([t["project"] for t in data["trains"]["targets"]], ["deploy"])
        errors = {p["label"]: p["merge_train_error"] for p in data["projects"]}
        self.assertIn(REFUSED, errors["app"])
        self.assertIsNone(errors["deploy"])

    def test_remote_is_listed_per_root_and_labelled(self):
        app, deploy = self.roots("app", "deploy")
        asked = []

        def remote(label, branch):
            def listing():
                asked.append(label)
                return {"branches": [branch], "pull_requests": [], "errors": []}
            return listing

        data = L.load_all([app, deploy], NOW, remotes=[remote("app", "probe/80-x"), remote("deploy", "probe/81-y")])
        self.assertEqual(asked, ["app", "deploy"])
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
        app, deploy = self.roots("app", "deploy")
        for root in (app, deploy):
            self.tool(root, train_replies())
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

    def test_links_use_each_projects_repository(self):
        app, deploy = make_project(self.base / "app"), make_project(self.base / "deploy")
        data = L.load_all([app, deploy], NOW)
        # The script never fills this list (Trains.test_approved_units_wait_to_be_submitted).
        data["trains"]["waiting"] = [{"project": "deploy", "issue": 116, "session": "eng"}]
        shown = render_page(data)["main"]
        for label in ("app", "deploy"):
            self.assertIn(f"https://github.com/org/{label}/issues/116", card(shown, 116, label))
        waiting = shown[shown.index("Waiting to be submitted:"):]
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

    def test_open_entry_of_an_earlier_schema_is_reported_once_for_migration(self):
        self.assertEqual(self.problems(eng=[entry(version, status="implementing", version=version) for version in (4, 5, 6)]),
                         [f'eng/{version}.json: written at schema {version}; move it to schema 7 as '
                          'references/ledger.md, "Moving from earlier schemas", says' for version in (4, 5, 6)])

    def test_archived_entry_of_an_earlier_schema_passes(self):
        self.assertEqual(self.problems(eng_archived=[dict(entry(version, version=version), updated=at(1))
                                                     for version in (3, 4, 5, 6)]), [])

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

    def test_landing_order_is_met_once_the_other_unit_is_on_the_target_branch(self):
        data = self.load(eng=[unit(311, lands_after=[312, 313]), unit(312, "integrated"), unit(313, "merged")])
        marked = next(e for e in self.session_of(data, "eng")["entries"] if e["issue"] == 311)
        self.assertEqual([(d["issue"], d["met"]) for d in marked["_lands_after"]], [(312, False), (313, True)])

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
                           NOW)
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
                              eng=[dict(entry(41, at(1), 7, "on the train"), blocked_on="train"),
                                   entry(42, at(1), 8, "approved")])
        self.assertNotIn(READY_NOT_QUEUED, " ".join(found["arch"] + found["eng"]))

    def test_returned_item_not_fixed_holds_it_back(self):
        items = [{"name": "typo in help text", "state": "fixed"}, {"name": "stale comment", "state": "being fixed"}]
        self.assertEqual(self.problems(eng=[unit(41, "approved", returned_items=items)]), {"arch": [], "eng": []})

    def test_unmet_dependency_holds_it_back_and_a_met_one_does_not(self):
        waiting = unit(41, "approved", [(40, "merged", None)])
        self.assertEqual(self.problems(eng=[waiting, entry(40, at(1), 7, "on the train")]),
                         {"arch": [], "eng": []})
        found = L.load(dependency_project(pathlib.Path(self.tmp.name) / "q", eng=[waiting, unit(40, "merged")]), NOW)
        self.assertEqual(next(s for s in found["sessions"] if s["dir"] == "eng")["problems"],
                         [f"eng/41.json: {READY_NOT_QUEUED}"])

    def test_unit_the_engineer_has_archived_is_not_reported(self):
        found = self.problems(arch=[unit(41, "approved")], eng_archived=[dict(entry(41), updated=at(1))])
        self.assertNotIn(READY_NOT_QUEUED, " ".join(found["arch"] + found["eng"]))


def link(issue):
    """How the page links an issue."""
    return f'<a href="https://github.com/org/p/issues/{issue}" target="_blank" rel="noopener">#{issue}</a>'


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
        self.assertIn(f'<span class="dep dep-met" title="now integrated">{link(240)} (integrated)</span>', shown)
        self.assertIn(f'<span class="dep dep-unmet" title="now in review">{link(217)} (merged, for end-to-end tests)'
                      '</span>', shown)
        self.assertIn(f'<span class="dep dep-unmet">lands after {link(312)}</span>', shown)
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
        self.assertIn(f'<span class="dep dep-unknown" title="in no ledger read">{link(8)} (merged)</span>', shown)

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
        self.assertIn(f'also under {link(240)}', under_217)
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


def tiles(shown):
    """The figures of a target's card: for the last 24 hours and for the last 7 days, each label with its value."""
    found = re.findall(r'<div class="tile"><div class="value">(.*?)</div><div class="label">(.*?)</div></div>', shown)
    half = len(found) // 2
    return [{label: re.sub("<[^>]+>", "", value) for value, label in part} for part in (found[:half], found[half:])]


@unittest.skipUnless(NODE, "node is needed to run the page's script")
class TrainShown(TrainCase):
    def train(self, *roots):
        """The page's merge train section."""
        shown = render_page(L.load_all(roots, NOW))["main"]
        return shown[shown.index("<h2>Merge train</h2>"):shown.index("<h2>Units</h2>")]

    def shown(self, replies):
        root = make_project(self.base / "p")
        self.tool(root, replies)
        return self.train(root)

    def car(self, shown, segment_id):
        start = shown.index(f'data-card="segment:p:{segment_id}"')
        return shown[start:shown.index("</details>", start)]

    def test_open_segments_are_shown_in_order_with_what_holds_them(self):
        failure = {"checks": [failed_check("unit", ["TestCacheEviction"], "https://github.com/org/p/actions/runs/902")],
                   "diff_files": ["cache.go"], "diff_file_count": 1, "attempts": 1}
        shown = self.shown(train_replies(train_status([
            segment(41, "passed", kind="urgent", tag="storage-group"),
            segment(42, "failed", blocked_by="failure_pending", failure=failure),
            segment(43, blocked_by="waiting_for_check", blocked_detail="2 required checks pending", tag="70")])))
        self.assertIn("3 segment(s) not ended", shown)
        self.assertEqual(re.findall(r'data-card="segment:p:(\d+)"', shown), ["41", "42", "43"])
        first, second, third = (self.car(shown, n) for n in (41, 42, 43))
        self.assertIn('<span class="pill t-passed">passed</span><span class="badge">urgent</span>', first)
        self.assertIn('<span class="mono">storage-group</span>', first)
        self.assertNotIn("blocked by", first)
        self.assertIn('<span class="pill t-failed">failed</span>', second)
        self.assertIn("blocked by failure pending", second)
        self.assertIn('<li>unit: failure — TestCacheEviction <a href="https://github.com/org/p/actions/runs/902"', second)
        self.assertIn("blocked by waiting for check: 2 required checks pending", third)
        self.assertIn(link(70), third)
        self.assertIn("for 1h 00m", third)

    def test_figures_are_shown_for_both_windows(self):
        week = train_report(
            landed=[(40, 2), (30, 72)], voided=[(39, 50, "cancelled", "")], retries=2, urgent_inserts=1,
            checks={"runs": 8, "passed": 6, "failed": 2, "median_run_seconds": 420},
            rates={"first_pass": 0.75, "first_pass_numerator": 3, "first_pass_denominator": 4,
                   "median_time_to_land_seconds": 5400},
            breakages=[{"since": utc(40), "failing": [], "closed_at": utc(38)}, {"since": utc(30), "failing": []}],
            jobs=[{"name": "e2e", "median_seconds": 900}, {"name": "unit", "median_seconds": 300}])
        day_shown, week_shown = tiles(self.shown(train_replies(day=train_report(), week=week)))
        self.assertEqual({label: value for label, value in week_shown.items() if label != "landed"}, {
            "median time to land": "1h 30m", "median run time": "7m", "first-pass rate": "75% (3/4)",
            "voided / retries / urgent": "1 / 2 / 1", "slowest checks, median": "e2e 15m, unit 5m",
            "breakages found / fixed, median to fix": "2 / 1, 2h 00m"})
        self.assertEqual((day_shown["first-pass rate"], day_shown["breakages found / fixed, median to fix"]),
                         ("–", "0 / 0, –"))

    def test_count_of_landed_segments_is_not_shown(self):
        self.assertNotIn("landed", tiles(self.shown(train_replies(day=train_report(landed=[(40, 2)]))))[0])

    def recent(self):
        shown = self.shown(train_replies(week=train_report(
            landed=[(40, 2), (30, 72)], voided=[(39, 1, "cancelled", "fails TestX")])))
        return shown[shown.index("3 most recently ended in the last 7 days"):]

    def test_ended_segments_are_listed_newest_first(self):
        rows = re.findall("<li.*?</li>", self.recent())
        self.assertEqual(["landed, took 1h 30m" in row for row in rows], [False, True, True])
        self.assertIn("voided: cancelled — fails TestX", rows[0])

    def test_voided_segment_is_not_linked_as_an_issue(self):
        self.assertNotIn("/issues/39", self.recent())

    def test_check_request_links_to_its_pull_request(self):
        shown = self.shown(train_replies(train_status([segment(41)])))
        self.assertIn("https://github.com/org/p/pull/141", self.car(shown, 41))

    def test_state_of_a_target(self):
        broken = {"since": utc(2), "failing": [failed_check("unit")], "last_passed": "c" * 40}
        for status, text in ((train_status(), ">idle<"), (train_status([segment(41)]), ">running<"),
                             (train_status(paused={"since": utc(1), "reason": "GitHub incident"}), "GitHub incident"),
                             (train_status(broken=broken), "broken for 2h 00m")):
            with self.subTest(text):
                root = make_project(self.base / re.sub("[^a-z]", "", text.lower()))
                self.tool(root, train_replies(status))
                self.assertIn(text, self.train(root))

    def test_broken_target_names_its_failing_checks(self):
        broken = {"since": utc(2), "failing": [failed_check("unit"), failed_check("lint")], "last_passed": "c" * 40}
        self.assertIn("unit, lint", self.shown(train_replies(train_status(broken=broken))))

    def test_failed_calls_are_shown_on_the_target(self):
        shown = self.shown(train_replies() | {"/main/status": (404, "target branch does not exist"),
                                              "/main/report": (400, "since is too early")})
        self.assertIn("/main/status: 404 target branch does not exist", shown)
        self.assertIn("Last 24 hours: /main/report: 400 since is too early", shown)
        self.assertIn("Last 7 days: /main/report: 400 since is too early", shown)

    def test_tool_not_running_is_shown_beside_the_other_projects(self):
        app, deploy = make_project(self.base / "app"), make_project(self.base / "deploy")
        register(app, unused_url())
        self.tool(deploy, train_replies())
        shown = self.train(app, deploy)
        self.assertRegex(shown, f'<span class="badge project">app</span>[^<]*unavailable: /config: [^<]*{REFUSED}')
        self.assertIn('<span class="badge project">deploy</span><span class="title mono">main</span>', shown)

    def test_project_without_the_tool_is_shown_unavailable(self):
        app, deploy = make_project(self.base / "app"), make_project(self.base / "deploy")
        self.tool(deploy, train_replies())
        self.assertRegex(self.train(app, deploy), '<span class="badge project">app</span>[^<]*unavailable: no merge-train tool in .mcp.json')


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
