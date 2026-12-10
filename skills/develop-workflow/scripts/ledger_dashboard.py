#!/usr/bin/env python3
"""Show every session's ledger under one or more projects on one page.

    ledger_dashboard.py <project root>...            write .workflow/dashboard.html under the first root
    ledger_dashboard.py <project root>... --serve    serve a page that rereads the ledgers
    ledger_dashboard.py <project root>... --serve --host <address>
                                                     serve on another address than 127.0.0.1
    ledger_dashboard.py <project root>... --trains   print the merge trains and their metrics as JSON

With several roots, everything shown is labelled with the project it belongs to:
the root's directory name, preceded by as many parent directories as it takes to
tell roots with the same name apart.

The script only reads the ledgers and lists the remote's branches and open pull
requests; it changes nothing. The format it checks is the one defined in
references/ledger.md.
"""

import argparse
import datetime
import http.server
import json
import pathlib
import math
import re
import socket
import statistics
import subprocess
import sys
import threading

TEMPLATE = pathlib.Path(__file__).resolve().parent.parent / "assets" / "dashboard.html"
PLACEHOLDER = "/*__LEDGER_DATA__*/null"

SESSION_FIELDS = {
    "schema_version": (int,),
    "session": (str,),
    "role": (str,),
    "project": (str,),
    "interaction": (str,),
    "interaction_log": (list,),
    "pre_authorizations": (list,),
    "repository": (str, type(None)),
    "for_user": (list,),
    "decisions": (list,),
    "aligned": (dict, type(None)),
    "updated": (str,),
}

HISTORY_FIELDS = {
    "schema_version": (int,),
    "for_user": (list,),
    "decisions": (list,),
}

ITEM_FIELDS = {
    "for_user": ("time", "issue", "what", "context", "problem", "options", "recommendation", "done"),
    "decisions": ("time", "issue", "what", "context", "problem", "options", "chosen", "why",
                  "reversible", "undo", "authorization"),
}

# Items archived under schema 3 keep their earlier shape; only the history files may hold them.
LEGACY_ITEM_FIELDS = {
    "for_user": ("time", "issue", "what", "recommendation", "done"),
    "decisions": ("time", "issue", "what", "why", "reversible", "undo", "authorization"),
}

ENTRY_FIELDS = {
    "schema_version": (int,),
    "kind": (str,),
    "name": (str,),
    "issue": (int,),
    "task": (int, type(None)),
    "mode": (str,),
    "landing": (str,),
    "plan": (str, type(None)),
    "plan_status": (str, type(None)),
    "plan_waits_for": (str, type(None)),
    "dispatcher": (str, type(None)),
    "engineer": (str, type(None)),
    "branch": (str, type(None)),
    "pull_request": (int, type(None)),
    "tip": (str, type(None)),
    "status": (str,),
    "status_inferred": (bool,),
    "depends_on": (list,),
    "lands_after": (list,),
    "blocked_on": (str, type(None)),
    "waiting_for": (str, type(None)),
    "owed_by_me": (list,),
    "owed_to_me": (list,),
    "returned_items": (list,),
    "queue_entered": (str, type(None)),
    "segment": (str, type(None)),
    "updated": (str,),
}

# Entries written before schema 5 have no queue fields, and those before schema 6 no dependency fields.
QUEUE_FIELDS = ("queue_entered", "segment")
DEPENDENCY_FIELDS = ("depends_on", "lands_after", "blocked_on")

ENTRY_ITEMS = {"depends_on": ("issue", "until", "items")}
ENTRY_ITEM_ALLOWED = {"depends_on": {"until": {"merged", "integrated", "approved"}}}
# waiting_for and plan_waits_for name what a unit waits on in one sentence, not its history.
WAIT_TEXT_LIMIT = 200

SEGMENT_FIELDS = {
    "schema_version": (int,),
    "target": (str,),
    "train_branch": (str,),
    "kind": (str,),
    "split_from": (str, type(None)),
    "units": (list,),
    "base": (str,),
    "head": (str, type(None)),
    "status": (str,),
    "runs": (list,),
    "failures": (list,),
    "outcomes": (list,),
    "built": (str,),
    "ended": (str, type(None)),
    "updated": (str,),
}

SEGMENT_ITEMS = {
    "units": ("issue", "branch", "tip"),
    "runs": ("what", "link", "started", "ended", "verdict"),
    "failures": ("test", "kind", "evidence", "issue"),
    "outcomes": ("issue", "outcome", "why"),
}

FAILURE_KINDS = ("infrastructure", "known intermittent", "new intermittent", "counts")
OUTCOMES = ("landed", "ejected", "dropped", "returned to waiting")
ENDED = {"landed", "bisected", "voided"}

BREAK_FIELDS = {
    "schema_version": (int,),
    "target": (str,),
    "since": (str,),
    "failing": (list,),
    "last_passed": (str, type(None)),
    "fix": (int, type(None)),
    "how": (str, type(None)),
    "fixed": (str, type(None)),
    "updated": (str,),
}

SCHEMA_VERSION = 6
# Files in archive/ are never rewritten, so those written under earlier schemas stay valid there.
ARCHIVE_SCHEMA_VERSIONS = {3, 4, 5, SCHEMA_VERSION}

# The statuses in the order a unit moves through them; a dependency has reached its `until`
# once the unit it names has reached that status or one after it.
STATUSES = ("queued not started", "implementing", "in review", "fixing", "approved", "on the train",
            "integrated", "merged", "cleaned up")
REACHED_FROM = {"approved": "approved", "integrated": "integrated", "merged": "merged"}
LANDED = {"merged", "cleaned up"}

ALLOWED = {
    "schema_version": {SCHEMA_VERSION},
    "role": {"architect", "engineer"},
    "interaction": {"interactive", "unattended"},
    "kind": {"task", "unit"},
    "mode": {"local", "hosted"},
    "landing": {"train", "platform"},
    "plan_status": {"unwritten", "drafting", "outline only", "written not dispatched", "dispatched"},
    "status": set(STATUSES),
    "blocked_on": {"architect", "engineer", "user", "train", "ci", "dependency", "load", "conflict"},
}

SEGMENT_ALLOWED = {
    "schema_version": {SCHEMA_VERSION},
    "kind": {"segment", "bisection part", "urgent change", "platform"},
    "status": {"checking", "passed", "failed", "bisecting"} | ENDED,
}

SEGMENT_ITEM_ALLOWED = {
    "runs": {"verdict": {"pass", "fail", None}},
    "failures": {"kind": set(FAILURE_KINDS)},
    "outcomes": {"outcome": set(OUTCOMES)},
}

BREAK_ALLOWED = {
    "schema_version": {SCHEMA_VERSION},
    "how": {"fix forward", "revert"},
}

# Windows the train metrics are computed over.
WINDOWS = {"24h": datetime.timedelta(days=1), "7d": datetime.timedelta(days=7)}
RECENT_SEGMENTS = 10
# The page shows what is open and what ended within the longest of them; archive/ holds the rest.
WINDOW = WINDOWS["7d"]
# The page shows this many decisions unfolded, so at least this many are read when the history holds them.
RECENT_DECISIONS = 10
HISTORY_DAY = re.compile(r"^(\d{4}-\d{2}-\d{2})\.json$")
# Finds the task an archived entry belongs to without parsing the file.
ENTRY_TASK = re.compile(rb'"task"\s*:\s*(\d+)')
# Silence after which a session with open work is shown as possibly stuck: three of its
# periods, the engineer's periodic report every 10 minutes and the architect's alignment
# every 60. Past INACTIVE_AFTER a session is taken to be gone, not stuck.
STALE_AFTER = {"engineer": datetime.timedelta(minutes=30), "architect": datetime.timedelta(minutes=180)}
INACTIVE_AFTER = datetime.timedelta(days=1)
# A written time later than the reading by more than this is reported, and never taken as a write.
CLOCK_SKEW = datetime.timedelta(minutes=5)
# The live page lists the remote at most this often; each listing is a network call.
REMOTE_EVERY = datetime.timedelta(minutes=5)
REMOTE_TIMEOUT = 60
# A work branch or probe branch, <type>/<issue number>-<short description>, and a train branch.
UNIT_BRANCH = re.compile(r"^[a-z]+/(\d+)-")
TRAIN_PREFIX = "train/"


def entry_fields(entry):
    """The fields an entry must have: those of the schema it was written under."""
    version = entry.get("schema_version") if isinstance(entry, dict) else None
    if version in (3, 4):
        return {name: types for name, types in ENTRY_FIELDS.items()
                if name not in QUEUE_FIELDS + DEPENDENCY_FIELDS}
    if version == 5:
        return {name: types for name, types in ENTRY_FIELDS.items() if name not in DEPENDENCY_FIELDS}
    return ENTRY_FIELDS


def check(obj, fields, where, archived=False, allowed=None, items=None, item_allowed=None):
    """Return the ways in which obj departs from the fixed format.

    archived admits what archive/ may still hold from earlier schemas. allowed
    and items default to those of session files and entries; item_allowed
    holds the enumerated fields of each list's items.
    """
    allowed = ALLOWED if allowed is None else allowed
    items = ITEM_FIELDS if items is None else items
    item_allowed = {} if item_allowed is None else item_allowed
    problems = []
    if not isinstance(obj, dict):
        return [f"{where}: not a JSON object"]
    for name, types in fields.items():
        if name not in obj:
            problems.append(f"{where}: field `{name}` is missing")
            continue
        value = obj[name]
        # bool is a subclass of int in Python; a number field must not accept true or false.
        if isinstance(value, bool) and bool not in types:
            problems.append(f"{where}: field `{name}` has the wrong type")
        elif not isinstance(value, types):
            problems.append(f"{where}: field `{name}` has the wrong type")
        elif name == "schema_version" and archived:
            if value not in ARCHIVE_SCHEMA_VERSIONS:
                problems.append(f"{where}: field `{name}` has the value {value!r}, which is not allowed")
        elif name == "schema_version" and value in ARCHIVE_SCHEMA_VERSIONS and value < SCHEMA_VERSION:
            problems.append(f"{where}: written at schema {value}; move it to schema {SCHEMA_VERSION} as "
                            "references/ledger.md, \"Moving from earlier schemas\", says")
        elif name in allowed and value is not None and value not in allowed[name]:
            problems.append(f"{where}: field `{name}` has the value {value!r}, which is not allowed")
    for name in obj:
        if name not in fields:
            problems.append(f"{where}: unknown field `{name}`")
    for name, keys in items.items():
        if name in fields and isinstance(obj.get(name), list):
            for index, item in enumerate(obj[name]):
                if not isinstance(item, dict):
                    problems.append(f"{where}: `{name}[{index}]` is not an object")
                    continue
                legacy = name in LEGACY_ITEM_FIELDS and archived and "context" not in item
                shape = LEGACY_ITEM_FIELDS[name] if legacy else keys
                missing = [key for key in shape if key not in item]
                if missing:
                    problems.append(f"{where}: `{name}[{index}]` lacks {', '.join(missing)}")
                elif "options" in shape and not (
                        isinstance(item["options"], list) and len(item["options"]) >= 2
                        and all(isinstance(option, str) for option in item["options"])):
                    problems.append(f"{where}: `{name}[{index}].options` is not a list of at least two options")
                for key, values in item_allowed.get(name, {}).items():
                    if key in item and (isinstance(item[key], (list, dict)) or item[key] not in values):
                        problems.append(f"{where}: `{name}[{index}].{key}` has the value {item[key]!r}, "
                                        "which is not allowed")
    return problems


def read_json(path, where):
    try:
        return json.loads(path.read_text(encoding="utf-8")), []
    except (OSError, ValueError) as error:
        return None, [f"{where}: cannot be read as JSON ({error})"]


def is_issue(value):
    """Whether a value is an issue number: an int, and not a bool."""
    return isinstance(value, int) and not isinstance(value, bool)


def dependency_problems(entry, where):
    """The ways the dependency fields and the wait texts of an open entry depart from the format."""
    problems = []
    for index, item in enumerate(entry.get("depends_on") if isinstance(entry.get("depends_on"), list) else []):
        if not isinstance(item, dict):
            continue
        if "issue" in item and not is_issue(item["issue"]):
            problems.append(f"{where}: `depends_on[{index}].issue` is not an issue number")
        if "items" in item and not isinstance(item["items"], (str, type(None))):
            problems.append(f"{where}: `depends_on[{index}].items` is neither a string nor null")
    lands_after = entry.get("lands_after")
    if isinstance(lands_after, list) and not all(is_issue(issue) for issue in lands_after):
        problems.append(f"{where}: `lands_after` holds something other than issue numbers")
    for name in ("waiting_for", "plan_waits_for"):
        text = entry.get(name)
        if isinstance(text, str) and len(text) > WAIT_TEXT_LIMIT:
            problems.append(f"{where}: `{name}` is {len(text)} characters, over {WAIT_TEXT_LIMIT}; rewrite it as "
                            "one sentence naming what it waits on, with progress and history left to the "
                            "reports and the issue")
    return problems


def read_entry(path, where, archived=False):
    """Read and check one entry file; the entry is None where it is not a JSON object."""
    entry, problems = read_json(path, where)
    if entry is None:
        return None, problems
    problems += check(entry, entry_fields(entry), where, archived, items=ENTRY_ITEMS, item_allowed=ENTRY_ITEM_ALLOWED)
    if not isinstance(entry, dict):
        return None, problems
    if not archived:
        problems += dependency_problems(entry, where)
    if str(entry.get("issue")) != path.stem:
        problems.append(f"{where}: `issue` differs from the file name")
    if archived and entry.get("status") != "cleaned up":
        problems.append(f"{where}: archived while `status` is {entry.get('status')!r}, not 'cleaned up'")
    return entry, problems


def read_entries(directory, label, archived=False):
    """Read and check the entry files in one directory."""
    entries, problems = [], []
    for path in sorted(directory.glob("*.json")):
        if path.name == "session.json":
            continue
        entry, found = read_entry(path, f"{label}/{path.name}", archived)
        problems += found
        if entry is not None:
            entries.append(entry)
    return entries, problems


def modified(path):
    """A file's modification time as a timestamp, or None where it is gone."""
    try:
        return path.stat().st_mtime
    except OSError:
        return None


def since_or_unknown(value, since):
    """Whether a ledger time is at or after since; a time that cannot be read counts as recent."""
    moment = parse_time(value)
    return moment is None or moment >= since


def file_stem(name):
    """The file name a segment or breakage file takes from a branch name."""
    return name.replace("/", "__")


def read_train(directory, label, archived=False, since=None):
    """Read and check the segment and breakage files under one ledger directory.

    Given since, only segments that ended and breakages fixed at or after it are kept,
    and a file last modified before it is not read at all.
    """
    found = {"segments": [], "breaks": []}
    problems = []
    kinds = (("train", SEGMENT_FIELDS, SEGMENT_ALLOWED, SEGMENT_ITEMS, SEGMENT_ITEM_ALLOWED),
             ("breaks", BREAK_FIELDS, BREAK_ALLOWED, {}, {}))
    for sub, fields, allowed, items, item_allowed in kinds:
        folder = directory / sub
        if not folder.is_dir():
            continue
        for path in sorted(folder.glob("*.json")):
            if since is not None:
                written = modified(path)
                if written is None or written < since.timestamp():
                    continue
            where = f"{label}/{sub}/{path.name}"
            data, errors = read_json(path, where)
            problems += errors
            if data is None:
                continue
            problems += check(data, fields, where, archived, allowed=allowed, items=items,
                              item_allowed=item_allowed)
            if not isinstance(data, dict):
                continue
            if sub == "train":
                if isinstance(data.get("train_branch"), str) and file_stem(data["train_branch"]) != path.stem:
                    problems.append(f"{where}: `train_branch` differs from the file name")
                status = data.get("status")
                if status in SEGMENT_ALLOWED["status"]:
                    if status in ENDED and data.get("ended") is None:
                        problems.append(f"{where}: `status` {status!r} has ended but `ended` is null")
                    elif status not in ENDED and data.get("ended") is not None:
                        problems.append(f"{where}: `ended` is set but `status` {status!r} "
                                        f"is not one of {', '.join(sorted(ENDED))}")
                    elif status not in ENDED and archived:
                        problems.append(f"{where}: archived but `status` {status!r} has not ended")
                if since is None or since_or_unknown(data.get("ended"), since):
                    found["segments"].append(dict(data, _archived=archived))
            else:
                if isinstance(data.get("target"), str) and not path.stem.startswith(file_stem(data["target"]) + "__"):
                    problems.append(f"{where}: `target` differs from the file name")
                if since is None or since_or_unknown(data.get("fixed"), since):
                    found["breaks"].append(dict(data, _archived=archived))
    return found, problems


def read_history(archive, label, since, held):
    """The history the page needs from one archive/: its decisions and any for_user item not done.

    It reads the daily files dated within the window and then older ones, newest first,
    until they and the held decisions of session.json come to RECENT_DECISIONS. A
    history.json of the layout before daily files is read whole. Returns None where
    no history file is read.
    """
    problems, days = [], []
    found = {"for_user": [], "decisions": []}
    read = False

    def take(path, where):
        nonlocal read
        data, errors = read_json(path, where)
        problems.extend(errors)
        if data is None:
            return
        problems.extend(check(data, HISTORY_FIELDS, where, archived=True))
        if not isinstance(data, dict):
            return
        read = True
        for name in ("for_user", "decisions"):
            items = data.get(name)
            if isinstance(items, list):
                found[name] += [i for i in items if isinstance(i, dict) and not (name == "for_user" and i.get("done"))]

    legacy = archive / "history.json"
    if legacy.is_file():
        problems.append(f"{label}/history.json: the layout before daily files; split it into "
                        "archive/history/<YYYY-MM-DD>.json by the day in each item's `time`, keeping the order, "
                        "then delete it")
        take(legacy, f"{label}/history.json")
    folder = archive / "history"
    if folder.is_dir():
        for path in sorted(folder.iterdir()):
            match = HISTORY_DAY.match(path.name)
            day = None
            if match and path.is_file():
                try:
                    day = datetime.date.fromisoformat(match.group(1))
                except ValueError:
                    day = None
            if day is None:
                problems.append(f"{label}/history/{path.name}: not named <YYYY-MM-DD>.json after a day; "
                                "rename it to the day it was written")
            else:
                days.append((day, path))
    for day, path in sorted(days, reverse=True):
        if day < since.date() and held + len(found["decisions"]) >= RECENT_DECISIONS:
            break
        take(path, f"{label}/history/{path.name}")
    return (found if read else None), problems


def parse_time(value):
    """A ledger time as a datetime, or None where it is not one."""
    try:
        return datetime.datetime.strptime(value, "%Y-%m-%dT%H:%M:%S%z")
    except (TypeError, ValueError):
        return None


def seconds(start, end):
    """Seconds from one ledger time to another, or None where either is missing."""
    start, end = parse_time(start), parse_time(end)
    return (end - start).total_seconds() if start and end and end >= start else None


def spread(values):
    """Count, median and 90th percentile (nearest rank) of some durations."""
    if not values:
        return {"count": 0, "median": None, "p90": None}
    ordered = sorted(values)
    return {"count": len(ordered), "median": statistics.median(ordered),
            "p90": ordered[math.ceil(0.9 * len(ordered)) - 1]}


def first_full_run(segment):
    runs = [r for r in segment.get("runs") or [] if isinstance(r, dict) and r.get("what") == "full run"]
    return runs[0] if runs else None


def metrics(segments, breaks, queue_entered, now, window):
    """The train metrics over the window that ends now, for one target branch."""
    def recent(value):
        moment = parse_time(value)
        return moment is not None and now - window <= moment <= now

    ended = [s for s in segments if s.get("status") in ENDED and recent(s.get("ended"))]
    landed = [s for s in ended if s.get("status") == "landed"]
    waits, runs = [], []
    outcomes = dict.fromkeys(OUTCOMES, 0)
    failures = dict.fromkeys(FAILURE_KINDS, 0)
    for segment in ended:
        for outcome in segment.get("outcomes") or []:
            kind = outcome.get("outcome") if isinstance(outcome, dict) else None
            # A landing counts where it happened; every other outcome counts in the segment that was
            # bisected, which gives each of its work branches' final outcome, and not again in a part.
            if kind == "landed" and segment.get("status") != "landed":
                continue
            if kind != "landed" and segment.get("kind") == "bisection part":
                continue
            if kind in outcomes:
                outcomes[kind] += 1
            if kind == "landed":
                wait = seconds(queue_entered.get(outcome.get("issue")), segment.get("ended"))
                if wait is not None:
                    waits.append(wait)
        for failure in segment.get("failures") or []:
            if isinstance(failure, dict) and failure.get("kind") in failures:
                failures[failure["kind"]] += 1
        run = first_full_run(segment)
        if run:
            duration = seconds(run.get("started"), run.get("ended"))
            if duration is not None:
                runs.append(duration)
    judged = [first_full_run(s) for s in ended if s.get("kind") != "bisection part"]
    judged = [r for r in judged if r and r.get("verdict") in ("pass", "fail")]
    fixes = [seconds(b.get("since"), b.get("fixed")) for b in breaks if recent(b.get("fixed"))]
    fixes = [f for f in fixes if f is not None]
    return {
        "units_landed": outcomes["landed"],
        "segments_landed": len(landed),
        "queue_to_land": spread(waits),
        "run_time": {"count": len(runs), "median": statistics.median(runs) if runs else None},
        "first_pass": {"passed": sum(r["verdict"] == "pass" for r in judged), "of": len(judged)},
        "bisections": sum(s.get("kind") == "segment" and s.get("status") == "bisected" for s in ended),
        "voided": sum(s.get("status") == "voided" for s in ended),
        "outcomes": outcomes,
        "failures": failures,
        "breaks": {"found": sum(recent(b.get("since")) for b in breaks), "fixed": len(fixes),
                   "median_to_fix": statistics.median(fixes) if fixes else None},
    }


def trains(sessions, now):
    """For each target branch: its open segments, latest ended ones, breakage and metrics."""
    segments, breaks, queue_entered, waiting = {}, {}, {}, []
    for s in sessions:
        info = s["session"] or {}
        if info.get("role") != "engineer":
            continue
        for segment in s["segments"]:
            if isinstance(segment.get("target"), str):
                segments.setdefault(segment["target"], []).append(dict(segment, _session=info.get("session")))
        for breakage in s["breaks"]:
            if isinstance(breakage.get("target"), str):
                breaks.setdefault(breakage["target"], []).append(breakage)
        for entry in s["entries"] + s["archived"]:
            if entry.get("queue_entered"):
                queue_entered[entry.get("issue")] = entry["queue_entered"]
        # The units of an integration group in the queue keep `integrated`; each records the queue fields.
        for entry in s["entries"]:
            if entry.get("status") in ("on the train", "integrated") and entry.get("queue_entered") \
                    and not entry.get("segment"):
                waiting.append({"issue": entry.get("issue"), "name": entry.get("name"), "branch": entry.get("branch"),
                                "queue_entered": entry["queue_entered"], "session": info.get("session")})
    waiting.sort(key=lambda w: str(w["queue_entered"]))
    out = {}
    for target in sorted(set(segments) | set(breaks)):
        mine = segments.get(target, [])
        theirs = breaks.get(target, [])
        open_breaks = sorted((b for b in theirs if not b.get("fixed")), key=lambda b: str(b.get("since")))
        out[target] = {
            "broken": open_breaks[0] if open_breaks else None,
            "open": sorted((x for x in mine if x.get("status") not in ENDED), key=lambda x: str(x.get("built"))),
            "recent": sorted((x for x in mine if x.get("status") in ENDED),
                             key=lambda x: str(x.get("ended")), reverse=True)[:RECENT_SEGMENTS],
            "metrics": {name: metrics(mine, theirs, queue_entered, now, span) for name, span in WINDOWS.items()},
        }
    return {"targets": out, "waiting": waiting}


def activity(session, entries, segments, breaks, now):
    """How long a session has written nothing, and whether that looks like a stuck session.

    A session writes at least at each periodic report (the engineer) or alignment (the
    architect), so silence past STALE_AFTER while it has open work means it is likely held
    by a prompt or a hung call. Past INACTIVE_AFTER the session is taken to be gone.
    """
    files = [session or {}] + list(entries) + [s for s in segments if not s.get("_archived")] + \
        [b for b in breaks if not b.get("_archived")]
    times = [(parse_time(f.get("updated")), f.get("updated")) for f in files if isinstance(f, dict)]
    times = [t for t in times if t[0] is not None and t[0] <= now + CLOCK_SKEW]
    if not times:
        return {"last_write": None, "quiet_for": None, "limit": None, "stale": False, "inactive": False}
    latest, written = max(times, key=lambda t: t[0])
    quiet = max(0.0, (now - latest).total_seconds())
    limit = STALE_AFTER.get((session or {}).get("role") or "")
    open_work = any(e.get("status") not in ("merged", "cleaned up") for e in entries) or \
        any(s.get("status") not in ENDED for s in segments if not s.get("_archived"))
    inactive = quiet > INACTIVE_AFTER.total_seconds()
    stale = bool(limit) and open_work and not inactive and quiet > limit.total_seconds()
    return {"last_write": written, "quiet_for": quiet, "limit": limit.total_seconds() if limit else None,
            "stale": stale, "inactive": inactive}


def future_times(label, session, entries, segments, breaks, now):
    """Report each open file whose `updated` lies ahead of the reading by more than CLOCK_SKEW."""
    files = [("session.json", session)] + [(f"{e.get('issue')}.json", e) for e in entries]
    files += [(f"train/{file_stem(str(s.get('train_branch')))}.json", s) for s in segments if not s.get("_archived")]
    files += [(f"breaks/ file for {b.get('target')} since {b.get('since')}", b) for b in breaks if not b.get("_archived")]
    problems = []
    for name, data in files:
        if not isinstance(data, dict):
            continue
        written = parse_time(data.get("updated"))
        if written is not None and written - now > CLOCK_SKEW:
            minutes = round((written - now).total_seconds() / 60)
            problems.append(f"{label}/{name}: `updated` {data.get('updated')} is {minutes} minutes after the time "
                            "the ledgers were read; write times from `date`")
    return problems


def remote_state(project, hosted):
    """The remote's branches and, in hosted mode, its open pull requests; None without an origin."""
    def run(command):
        try:
            done = subprocess.run(command, cwd=project, capture_output=True, text=True, timeout=REMOTE_TIMEOUT)
        except (OSError, subprocess.TimeoutExpired) as error:
            return "", f"{' '.join(command[:3])} failed: {error}"
        if done.returncode != 0:
            return "", f"{' '.join(command[:3])} failed: {done.stderr.strip() or done.returncode}"
        return done.stdout, None

    _, error = run(["git", "remote", "get-url", "origin"])
    if error is not None:
        return None
    state = {"branches": [], "pull_requests": [], "errors": []}
    output, error = run(["git", "ls-remote", "--heads", "origin"])
    if error is not None:
        state["errors"].append(error)
    else:
        state["branches"] = sorted(line.split("refs/heads/", 1)[1] for line in output.splitlines()
                                   if "refs/heads/" in line)
    if hosted:
        output, error = run(["gh", "pr", "list", "--state", "open", "--limit", "1000",
                             "--json", "number,headRefName"])
        if error is not None:
            state["errors"].append(error)
        else:
            try:
                state["pull_requests"] = [{"number": item["number"], "head": item["headRefName"]}
                                          for item in json.loads(output)]
            except (ValueError, KeyError, TypeError) as error:
                state["errors"].append(f"gh pr list gave unreadable output: {error}")
    return state


class RemoteCache:
    """remote_state, listed again only when the last listing is older than REMOTE_EVERY."""

    def __init__(self, project):
        self.project, self.lock, self.when, self.hosted, self.state = project, threading.Lock(), None, None, None

    def __call__(self, hosted):
        with self.lock:
            now = datetime.datetime.now().astimezone()
            if self.when is None or hosted != self.hosted or now - self.when >= REMOTE_EVERY:
                self.state, self.when, self.hosted = remote_state(self.project, hosted), now, hosted
            return self.state


def remote_leftovers(sessions, remote):
    """What on the remote no open entry or running segment accounts for, as ledger.md "Reconciling" says."""
    if not remote:
        return []
    statuses = {}
    for s in sessions:
        for e in s["entries"]:
            if isinstance(e.get("issue"), int):
                statuses.setdefault(e["issue"], set()).add(e.get("status"))
    running = {g.get("train_branch") for s in sessions for g in s["segments"]
               if not g.get("_archived") and g.get("status") not in ENDED}

    def why(branch):
        if branch.startswith(TRAIN_PREFIX):
            return None if branch in running else "no segment that has not ended holds it"
        match = UNIT_BRANCH.match(branch)
        if not match:
            return None
        issue = int(match.group(1))
        if issue not in statuses:
            return f"no open entry has issue #{issue}"
        if statuses[issue] == {"cleaned up"}:
            return f"unit #{issue} is cleaned up"
        return None

    found = [f"origin: {error}" for error in remote.get("errors", [])]
    for branch in remote.get("branches", []):
        reason = why(branch)
        if reason is not None:
            then = "delete the branch" if branch.startswith(TRAIN_PREFIX) else \
                "delete the branch once its content is on the target branch"
            found.append(f"origin/{branch}: {reason}; {then}")
    for pull in remote.get("pull_requests", []):
        reason = why(pull["head"])
        if reason is not None:
            found.append(f"pull request #{pull['number']} on {pull['head']}: {reason}; close it")
    return found


def read_session(directory, now, since):
    """One session's ledger: everything open, the train files and history the window needs, no archived entry."""
    problems = []
    session = None
    session_file = directory / "session.json"
    if session_file.is_file():
        session, found = read_json(session_file, f"{directory.name}/session.json")
        problems += found
        if session is not None:
            problems += check(session, SESSION_FIELDS, f"{directory.name}/session.json")
            if isinstance(session, dict) and session.get("session") not in (None, directory.name):
                problems.append(f"{directory.name}/session.json: `session` differs from the directory name")
            if not isinstance(session, dict):
                session = None
    else:
        problems.append(f"{directory.name}: session.json is missing")
    if isinstance(session, dict) and isinstance(session.get("aligned"), dict):
        missing = [key for key in ("time", "main") if key not in session["aligned"]]
        if missing:
            problems.append(f"{directory.name}/session.json: `aligned` lacks {', '.join(missing)}")
    entries, found = read_entries(directory, directory.name)
    problems += found
    train, found = read_train(directory, directory.name)
    problems += found
    archive = directory / "archive"
    history = None
    if archive.is_dir():
        old_train, found = read_train(archive, f"{directory.name}/archive", archived=True, since=since)
        problems += found
        train["segments"] += old_train["segments"]
        train["breaks"] += old_train["breaks"]
        held = session.get("decisions") if isinstance(session, dict) else None
        history, found = read_history(archive, f"{directory.name}/archive", since,
                                      len(held) if isinstance(held, list) else 0)
        problems += found
    problems += future_times(directory.name, session, entries, train["segments"], train["breaks"], now)
    return {"dir": directory.name, "session": session, "entries": entries, "archived": [], "history": history,
            "segments": train["segments"], "breaks": train["breaks"], "problems": problems,
            "activity": activity(session, entries, train["segments"], train["breaks"], now)}


def read_archived(ledgers, since):
    """Read into each session the archived entries the page needs, and no other.

    ledgers pairs each session's directory with what read_session made of it. Needed
    are the entries written at or after since (a file last modified before it is not
    read), and however old: an entry with the issue of an open entry, the task of an
    open unit, a unit landed by a segment read, and the units of every task open or read.
    """
    def issue_of(value):
        return value if isinstance(value, int) and not isinstance(value, bool) else None

    found = [{} for _ in ledgers]
    unread = [{} for _ in ledgers]

    def take(index, path):
        directory, session = ledgers[index]
        entry, problems = read_entry(path, f"{directory.name}/archive/{path.name}", archived=True)
        session["problems"] += problems
        return entry

    for index, (directory, _) in enumerate(ledgers):
        archive = directory / "archive"
        for path in sorted(archive.glob("*.json")) if archive.is_dir() else []:
            if path.name == "history.json":
                continue
            written = modified(path)
            if written is None:
                continue
            if written < since.timestamp():
                unread[index][path.name] = path
                continue
            entry = take(index, path)
            if entry is not None and since_or_unknown(entry.get("updated"), since):
                found[index][path.name] = entry

    sessions = [session for _, session in ledgers]
    named = {issue_of(e.get("issue")) for s in sessions for e in s["entries"]}
    named |= {issue_of(e.get("task")) for s in sessions for e in s["entries"] if e.get("kind") == "unit"}
    named |= {issue_of(o.get("issue")) for s in sessions for g in s["segments"] for o in g.get("outcomes") or []
              if isinstance(o, dict) and o.get("outcome") == "landed"}
    named |= {issue_of(d.get("issue")) for s in sessions for e in s["entries"]
              for d in (e.get("depends_on") if isinstance(e.get("depends_on"), list) else []) if isinstance(d, dict)}
    named |= {issue_of(n) for s in sessions for e in s["entries"]
              for n in (e.get("lands_after") if isinstance(e.get("lands_after"), list) else [])}
    for index in range(len(ledgers)):
        for issue in sorted(n for n in named if n is not None):
            path = unread[index].pop(f"{issue}.json", None)
            if path is not None:
                entry = take(index, path)
                if entry is not None:
                    found[index][path.name] = entry

    tasks = {issue_of(e.get("issue")) for s in sessions for e in s["entries"] if e.get("kind") == "task"}
    tasks |= {issue_of(e.get("issue")) for mine in found for e in mine.values() if e.get("kind") == "task"}
    tasks.discard(None)
    if tasks:
        for index in range(len(ledgers)):
            for name, path in sorted(unread[index].items()):
                try:
                    match = ENTRY_TASK.search(path.read_bytes())
                except OSError:
                    continue
                if match and int(match.group(1)) in tasks:
                    entry = take(index, path)
                    if entry is not None and entry.get("task") in tasks:
                        found[index][name] = entry
    for (_, session), mine in zip(ledgers, found):
        session["archived"] = [mine[name] for name in sorted(mine)]


def reached(status, until):
    """Whether a unit at this status has reached a dependency's `until`."""
    if status not in STATUSES or until not in REACHED_FROM:
        return False
    return STATUSES.index(status) >= STATUSES.index(REACHED_FROM[until])


def furthest(views):
    """The furthest status the entries of one issue record; an archived entry counts as cleaned up."""
    statuses = ["cleaned up" if archived else entry.get("status") for entry, archived in views]
    known = [status for status in statuses if status in STATUSES]
    return max(known, key=STATUSES.index) if known else None


def dependencies(sessions):
    """Mark each entry's dependencies as met or not, and report what the sessions should act on.

    Each entry gains `_depends_on`, its `depends_on` with the furthest status the
    depended-on unit has reached in any ledger of the project and whether that meets
    `until`, and `_lands_after`, with whether each unit it lands after has landed. The
    problems are added to the sessions': a unit still blocked on dependencies that are
    all met, an approved unit ready to board that is not in the merge queue, and an
    issue whose status two sessions record differently.
    """
    views = {}
    for s in sessions:
        for entries, archived in ((s["entries"], False), (s["archived"], True)):
            for entry in entries:
                if is_issue(entry.get("issue")):
                    views.setdefault(entry["issue"], []).append((entry, archived, s))
    # A session with an open entry for an issue reopened later is read from that entry, not its archived one.
    for issue, found in views.items():
        reopened = [s for _, archived, s in found if not archived]
        views[issue] = [(e, a, s) for e, a, s in found if not (a and any(s is r for r in reopened))]
    status_of = {issue: furthest([(e, a) for e, a, _ in found]) for issue, found in views.items()}

    for s in sessions:
        for entries, archived in ((s["entries"], False), (s["archived"], True)):
            for entry in entries:
                needs = []
                for item in entry.get("depends_on") if isinstance(entry.get("depends_on"), list) else []:
                    if not isinstance(item, dict):
                        continue
                    status = status_of.get(item.get("issue")) if is_issue(item.get("issue")) else None
                    needs.append({"issue": item.get("issue"), "until": item.get("until"), "items": item.get("items"),
                                  "status": status, "met": status is not None and reached(status, item.get("until"))})
                after = [{"issue": issue, "status": status_of.get(issue), "met": status_of.get(issue) in LANDED}
                         for issue in (entry.get("lands_after") if isinstance(entry.get("lands_after"), list) else [])
                         if is_issue(issue)]
                entry["_depends_on"], entry["_lands_after"] = needs, after
                if not archived and needs and all(n["met"] for n in needs) and entry.get("blocked_on") == "dependency":
                    met = ", ".join(f"#{n['issue']} {n['status']}" for n in needs)
                    s["problems"].append(f"{s['dir']}/{entry.get('issue')}.json: every dependency has reached its "
                                         f"`until` ({met}) while `blocked_on` is 'dependency'; the unit can proceed")

    # An approved unit with nothing left to fix and nothing to wait for boards at once; the
    # engineer boards it, so its entry is the one judged and the one the problem goes to.
    for issue in sorted(views):
        if status_of[issue] != "approved":
            continue
        held = sorted(((e, s) for e, archived, s in views[issue] if not archived),
                      key=lambda p: ((p[1]["session"] or {}).get("role") != "engineer", p[1]["dir"]))
        if not held:
            continue
        entry, s = held[0]
        items = entry.get("returned_items") if isinstance(entry.get("returned_items"), list) else []
        if entry.get("kind") == "unit" and entry.get("status") == "approved" and entry.get("queue_entered") is None \
                and all(isinstance(i, dict) and i.get("state") == "fixed" for i in items) \
                and all(n["met"] for n in entry["_depends_on"]):
            s["problems"].append(f"{s['dir']}/{issue}.json: approved and ready, with every returned item fixed and "
                                 "every dependency met, but not in the merge queue (`queue_entered` is null); it "
                                 "boards now, as references/engineer.md, \"Merge train\", says")

    for issue in sorted(views):
        found = views[issue]
        for i, (first, first_archived, one) in enumerate(found):
            for second, second_archived, other in found[i + 1:]:
                if one is other or (first_archived and second_archived):
                    continue
                if first.get("status") == second.get("status"):
                    continue
                pair = sorted([(one, first, first_archived), (other, second, second_archived)],
                              key=lambda p: ((p[0]["session"] or {}).get("role") != "architect", p[0]["dir"]))
                described = " and ".join(
                    f"{p[0]['dir']}{'/archive' if p[2] else ''}/{issue}.json has {p[1].get('status')!r} "
                    f"(updated {p[1].get('updated')})" for p in pair)
                pair[0][0]["problems"].append(f"#{issue}: the sessions record different statuses: {described}; "
                                              "reconcile as references/ledger.md, \"Reconciling\", says")


def load(project, now=None, remote=None):
    """Collect every session's ledger under <project>/.workflow/ledgers/: what is open, and what the window needs."""
    now = now or datetime.datetime.now().astimezone()
    since = now - WINDOW
    root = project / ".workflow" / "ledgers"
    sessions = []
    if root.is_dir():
        ledgers = [(directory, read_session(directory, now, since))
                   for directory in sorted(p for p in root.iterdir() if p.is_dir())]
        read_archived(ledgers, since)
        sessions = [session for _, session in ledgers]
        dependencies(sessions)
    # The archived entries read are only the recent ones; a repository named in session.json is hosted too.
    hosted = any(e.get("mode") == "hosted" for s in sessions for e in s["entries"] + s["archived"]) or \
        any(isinstance(s["session"], dict) and isinstance(s["session"].get("repository"), str) for s in sessions)
    return {
        "project": project.name,
        "generated": now.isoformat(timespec="seconds"),
        "window_days": WINDOW.days,
        "sessions": sessions,
        "trains": trains(sessions, now),
        "remote": remote_leftovers(sessions, remote(hosted)) if remote else [],
    }


def project_labels(projects):
    """A short label for each root: its name, with parent directories added until no two labels are the same."""
    parts = [p.parts[1:] if p.anchor and len(p.parts) > 1 else p.parts for p in projects]
    depth = [1] * len(projects)
    while True:
        labels = ["/".join(parts[i][-depth[i]:]) for i in range(len(projects))]
        clashing = [i for i, text in enumerate(labels) if labels.count(text) > 1 and depth[i] < len(parts[i])]
        if not clashing:
            return labels
        for i in clashing:
            depth[i] += 1


def load_all(projects, now=None, remotes=None):
    """Read every root's ledgers and merge them, each part labelled with its project.

    remotes gives, for each root in turn, the remote listing that load takes, or None.
    """
    now = now or datetime.datetime.now().astimezone()
    unique = []
    for root in projects:
        root = pathlib.Path(root).resolve()
        if root not in unique:
            unique.append(root)
    remotes = list(remotes) if remotes is not None else [None] * len(projects)
    remote_of = {}
    for root, remote in zip(projects, remotes):
        remote_of.setdefault(pathlib.Path(root).resolve(), remote)
    labels = project_labels(unique)
    merged = {"project": ", ".join(labels), "labelled": len(unique) > 1, "projects": [],
              "generated": now.isoformat(timespec="seconds"), "window_days": WINDOW.days, "sessions": [],
              "trains": {"targets": [], "waiting": []}, "remote": []}
    for root, label in zip(unique, labels):
        data = load(root, now, remote_of.get(root))
        repository = next((s["session"]["repository"] for s in data["sessions"]
                           if isinstance(s["session"], dict) and isinstance(s["session"].get("repository"), str)), None)
        merged["projects"].append({"label": label, "repository": repository})
        merged["sessions"] += [dict(s, project=label) for s in data["sessions"]]
        merged["trains"]["targets"] += [dict(train, project=label, target=target)
                                        for target, train in data["trains"]["targets"].items()]
        merged["trains"]["waiting"] += [dict(w, project=label) for w in data["trains"]["waiting"]]
        merged["remote"] += [{"project": label, "problem": problem} for problem in data["remote"]]
    return merged


def page(data=None):
    """The dashboard page, with the data embedded when given."""
    template = TEMPLATE.read_text(encoding="utf-8")
    if data is None:
        return template
    # "</" is escaped so that a string in the data cannot close the script element.
    embedded = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    return template.replace(PLACEHOLDER, embedded)


def serve(projects, host, port):
    remotes = [RemoteCache(project) for project in projects]

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path in ("/", "/index.html"):
                body, kind = page().encode("utf-8"), "text/html; charset=utf-8"
            elif self.path.split("?")[0] == "/data.json":
                body = json.dumps(load_all(projects, remotes=remotes), ensure_ascii=False).encode("utf-8")
                kind = "application/json; charset=utf-8"
            else:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format, *args):
            """Stay quiet: the page asks for the data every few seconds."""

    class Server(http.server.ThreadingHTTPServer):
        address_family = socket.AF_INET6 if ":" in host else socket.AF_INET

    server = Server((host, port), Handler)
    shown = f"[{host}]" if ":" in host else host
    print(f"Ledger dashboard for {', '.join(map(str, projects))} at http://{shown}:{server.server_address[1]}/", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("project", nargs="*", default=["."],
                        help="the project roots (default: the current directory)")
    parser.add_argument("--serve", action="store_true", help="serve a page that rereads the ledgers every few seconds")
    parser.add_argument("--host", default="127.0.0.1", help="address for --serve to bind (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=3120, help="port for --serve (default: 3120; 0 picks a free one)")
    parser.add_argument("--trains", action="store_true", help="print the merge trains and their metrics as JSON")
    parser.add_argument("--output",
                        help="where to write the snapshot (default: <first project root>/.workflow/dashboard.html)")
    args = parser.parse_args()

    projects = [pathlib.Path(project).resolve() for project in args.project]
    for project in projects:
        if not project.is_dir():
            sys.exit(f"{project} is not a directory")
    if args.serve:
        serve(projects, args.host, args.port)
        return

    remotes = None if args.trains else [lambda hosted, project=project: remote_state(project, hosted)
                                         for project in projects]
    data = load_all(projects, remotes=remotes)
    if args.trains:
        print(json.dumps(data["trains"], ensure_ascii=False, indent=2))
        return
    output = pathlib.Path(args.output).resolve() if args.output else projects[0] / ".workflow" / "dashboard.html"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(page(data), encoding="utf-8")
    problems = sum(len(s["problems"]) for s in data["sessions"])
    entries = sum(len(s["entries"]) for s in data["sessions"])
    print(f"Wrote {output}: {len(data['projects'])} projects, {len(data['sessions'])} sessions, {entries} entries, "
          f"{problems} format problems, {len(data['remote'])} left over on the remote")


if __name__ == "__main__":
    main()
