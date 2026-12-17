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

The script reads the ledgers, lists the remote's branches and open pull requests,
and, for a project in train mode, calls the merge-train tool's own operations for
the train it shows; it changes nothing anywhere. The ledger format it checks is
the one defined in references/ledger.md.
"""

import argparse
import datetime
import http.client
import http.server
import json
import pathlib
import re
import socket
import subprocess
import sys
import threading
import urllib.error
import urllib.parse
import urllib.request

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
    "repository": (str,),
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
    "segment_id": (int, type(None)),
    "segment_branch": (str, type(None)),
    "updated": (str,),
}

# Entries written at schema 6 or earlier carry `mode` and a bare `segment` (a train branch
# name) instead of `segment_id` and `segment_branch`; references/ledger.md, "Moving from
# earlier schemas", describes the move to schema 7.
LEGACY_ENTRY_FIELDS = dict(
    {name: types for name, types in ENTRY_FIELDS.items() if name not in ("segment_id", "segment_branch")},
    mode=(str,), segment=(str, type(None)),
)

# Entries written before schema 5 have no queue fields, and those before schema 6 no dependency fields.
QUEUE_FIELDS = ("queue_entered", "segment")
DEPENDENCY_FIELDS = ("depends_on", "lands_after", "blocked_on")

ENTRY_ITEMS = {"depends_on": ("issue", "until", "items")}
ENTRY_ITEM_ALLOWED = {"depends_on": {"until": {"merged", "integrated", "approved"}}}
# waiting_for and plan_waits_for name what a unit waits on in one sentence, not its history.
WAIT_TEXT_LIMIT = 200

SCHEMA_VERSION = 7
# Files in archive/ are never rewritten, so those written under earlier schemas stay valid there.
ARCHIVE_SCHEMA_VERSIONS = {3, 4, 5, 6, SCHEMA_VERSION}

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
    "landing": {"train", "platform"},
    "plan_status": {"unwritten", "drafting", "outline only", "written not dispatched", "dispatched"},
    "status": set(STATUSES),
    "blocked_on": {"architect", "engineer", "user", "train", "ci", "dependency", "load", "conflict"},
}

# Windows the train metrics are computed over, and asked of `train.report`'s `since`.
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
# The UTC time in the last part of a train branch's name, and how long after it the branch
# may still be on its way to `train.submit`.
TRAIN_TIME = re.compile(r"/(\d{8})[T-]?(\d{6})(?!\d)[^/]*$")
TRAIN_SUBMIT_WITHIN = datetime.timedelta(hours=1)

# The merge-train tool's MCP registration ends in this path (host module, `.mcp.json`
# fragment); its HTTP operations sit under this fixed prefix regardless of the MCP path.
MCP_URL_SUFFIX = "/mcp/train"
TRAIN_API_PREFIX = "/api/v1/trains"
TRAIN_HTTP_TIMEOUT = 5


def entry_fields(entry):
    """The fields an entry must have: those of the schema it was written under."""
    version = entry.get("schema_version") if isinstance(entry, dict) else None
    if version in (3, 4):
        return {name: types for name, types in LEGACY_ENTRY_FIELDS.items()
                if name not in QUEUE_FIELDS + DEPENDENCY_FIELDS}
    if version == 5:
        return {name: types for name, types in LEGACY_ENTRY_FIELDS.items() if name not in DEPENDENCY_FIELDS}
    if version == 6:
        return LEGACY_ENTRY_FIELDS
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


def merge_train_base(project):
    """The merge-train tool's HTTP API base URL for a project, or None if none is registered.

    Found from the `mcpServers` entry in the project's `.mcp.json` whose `url` ends in the
    merge-train tool's fixed MCP path; the HTTP operations sit under TRAIN_API_PREFIX on the
    same origin regardless of that path (design-train.md, "外部接口契约").
    """
    data, _ = read_json(project / ".mcp.json", "")
    servers = data.get("mcpServers") if isinstance(data, dict) else None
    if not isinstance(servers, dict):
        return None
    for entry in servers.values():
        url = entry.get("url") if isinstance(entry, dict) else None
        if isinstance(url, str) and url.endswith(MCP_URL_SUFFIX):
            parsed = urllib.parse.urlsplit(url)
            return f"{parsed.scheme}://{parsed.netloc}{TRAIN_API_PREFIX}"
    return None


def train_target_path(target):
    """A target branch name as a path segment: `train.status`'s path uses `~` for `/`."""
    return target.replace("/", "~")


def train_api_get(base, path, params=None):
    """GET one merge-train HTTP operation; returns (data, error), error None on success.

    The tool listens on this host only, so a proxy set for the environment is not used.
    """
    url = base + path
    if params:
        url += "?" + urllib.parse.urlencode(params)
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(url, timeout=TRAIN_HTTP_TIMEOUT) as response:
            data = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        with error:
            try:
                detail = json.loads(error.read().decode("utf-8")).get("detail")
            except (OSError, ValueError, AttributeError, http.client.HTTPException):
                detail = None
        return None, f"{path}: {error.code} {detail or error.reason}"
    except (OSError, ValueError, http.client.HTTPException) as error:
        return None, f"{path}: {error}"
    if not isinstance(data, dict):
        return None, f"{path}: the answer is not a JSON object"
    return data, None


def train_target_names(base):
    """The target branches the merge-train tool holds, as (names, error)."""
    config, error = train_api_get(base, "/config")
    if error is not None:
        return [], error
    targets = config.get("targets")
    if not isinstance(targets, list):
        return [], "/config: the answer has no list of targets"
    return [t["name"] for t in targets if isinstance(t, dict) and isinstance(t.get("name"), str)], None


def segment_branches(answers):
    """The branches of the open segments in `train.status` answers, (status, error) each; None unless all can be read.

    A 404 counts as read: the target branch is gone, and the tool voided its segments.
    """
    branches = set()
    for status, error in answers:
        if error is not None and ": 404 " in error:
            continue
        segments = status.get("segments") if isinstance(status, dict) else None
        if not isinstance(segments, list):
            return None
        for segment in segments:
            branch = segment.get("branch") if isinstance(segment, dict) else None
            if not isinstance(branch, str):
                return None
            branches.add(branch)
    return branches


def open_segments(project):
    """The branches of a project's open segments; None without a merge-train tool or where not all can be read."""
    base = merge_train_base(project)
    if base is None:
        return None
    names, error = train_target_names(base)
    if error is not None:
        return None
    return segment_branches([train_api_get(base, f"/{train_target_path(name)}/status") for name in names])


def train_targets(project, now, expected):
    """Each of a project's target branches' open segments and windowed metrics.

    Returns (targets, error): targets is a dict keyed by target branch name, each holding
    the `train.status` snapshot and a `train.report` for every window in WINDOWS. error says
    why there is no train to show: the registered tool does not answer, or none is registered
    although the project has units that land by the train (expected).
    """
    base = merge_train_base(project)
    if base is None:
        return {}, "no merge-train tool in .mcp.json" if expected else None
    names, error = train_target_names(base)
    if error is not None:
        return {}, error
    out = {}
    for name in names:
        segment = train_target_path(name)
        status, status_error = train_api_get(base, f"/{segment}/status")
        reports = {}
        for window, span in WINDOWS.items():
            since_param = (now - span).astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            report, report_error = train_api_get(base, f"/{segment}/report", {"since": since_param})
            reports[window] = report if report_error is None else {"error": report_error}
        out[name] = {"status": status, "error": status_error, "reports": reports}
    return out, None


def trains(sessions):
    """Units in train mode that are approved but not yet submitted to the merge-train tool."""
    held = {}
    # Both roles hold an entry for a unit; the engineer boards it, so its entry is the one judged.
    for s in sorted(sessions, key=lambda s: ((s["session"] or {}).get("role") != "engineer", s["dir"])):
        for entry in s["entries"]:
            held.setdefault(str(entry.get("issue")), (entry, (s["session"] or {}).get("session")))
    return {"waiting": [
        {"issue": entry.get("issue"), "name": entry.get("name"), "branch": entry.get("branch"), "session": session}
        for _, (entry, session) in sorted(held.items())
        if entry.get("landing") == "train" and entry.get("status") == "approved" and not entry.get("queue_entered")]}


def activity(session, entries, now):
    """How long a session has written nothing, and whether that looks like a stuck session.

    A session writes at least at each periodic report (the engineer) or alignment (the
    architect), so silence past STALE_AFTER while it has open work means it is likely held
    by a prompt or a hung call. Past INACTIVE_AFTER the session is taken to be gone.
    """
    files = [session or {}] + list(entries)
    times = [(parse_time(f.get("updated")), f.get("updated")) for f in files if isinstance(f, dict)]
    times = [t for t in times if t[0] is not None and t[0] <= now + CLOCK_SKEW]
    if not times:
        return {"last_write": None, "quiet_for": None, "limit": None, "stale": False, "inactive": False}
    latest, written = max(times, key=lambda t: t[0])
    quiet = max(0.0, (now - latest).total_seconds())
    limit = STALE_AFTER.get((session or {}).get("role") or "")
    open_work = any(e.get("status") not in ("merged", "cleaned up") for e in entries)
    inactive = quiet > INACTIVE_AFTER.total_seconds()
    stale = bool(limit) and open_work and not inactive and quiet > limit.total_seconds()
    return {"last_write": written, "quiet_for": quiet, "limit": limit.total_seconds() if limit else None,
            "stale": stale, "inactive": inactive}


def future_times(label, session, entries, now):
    """Report each open file whose `updated` lies ahead of the reading by more than CLOCK_SKEW."""
    files = [("session.json", session)] + [(f"{e.get('issue')}.json", e) for e in entries]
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


def remote_state(project):
    """The remote's branches and open pull requests; None where it has no origin.

    `segments` holds the branches of the segments open just before the listing, as
    open_segments gives them.
    """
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
    state = {"branches": [], "pull_requests": [], "segments": open_segments(project), "errors": []}
    output, error = run(["git", "ls-remote", "--heads", "origin"])
    if error is not None:
        state["errors"].append(error)
    else:
        state["branches"] = sorted(line.split("refs/heads/", 1)[1] for line in output.splitlines()
                                   if "refs/heads/" in line)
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
        self.project, self.lock, self.when, self.state = project, threading.Lock(), None, None

    def __call__(self):
        with self.lock:
            now = datetime.datetime.now().astimezone()
            if self.when is None or now - self.when >= REMOTE_EVERY:
                self.state, self.when = remote_state(self.project), now
            return self.state


def train_branch_time(branch):
    """The time in a train branch's name, or None where it holds none."""
    match = TRAIN_TIME.search(branch)
    try:
        return datetime.datetime.strptime("".join(match.groups()) + "+0000", "%Y%m%d%H%M%S%z") if match else None
    except ValueError:
        return None


def remote_leftovers(sessions, remote, segments=None, now=None):
    """What on the remote no open entry accounts for, as ledger.md "Reconciling" says.

    The merge-train tool deletes a `train/<target>/<time>` branch only when its segment
    lands, so one that no open segment has is left over once TRAIN_SUBMIT_WITHIN has passed
    since the time in its name. segments holds the branches of the segments open at now.
    The listing may be older, and a segment that landed since has lost its branch, so the
    segments open at the listing are spared too. Where either set is None, no train branch
    is judged. A pull request on one is the tool's check request and never reported. In
    platform mode the branches the platform's queue checks are not named this way and are
    matched as any work branch is.
    """
    if not remote:
        return []
    statuses = {}
    for s in sessions:
        for e in s["entries"]:
            if isinstance(e.get("issue"), int):
                statuses.setdefault(e["issue"], set()).add(e.get("status"))

    def why(branch):
        if branch.startswith(TRAIN_PREFIX):
            return None
        match = UNIT_BRANCH.match(branch)
        if not match:
            return None
        issue = int(match.group(1))
        if issue not in statuses:
            return f"no open entry has issue #{issue}"
        if statuses[issue] == {"cleaned up"}:
            return f"unit #{issue} is cleaned up"
        return None

    listed = remote.get("segments")

    def ended(branch):
        if segments is None or listed is None or branch in segments or branch in listed:
            return False
        built = train_branch_time(branch)
        return built is None or now - built >= TRAIN_SUBMIT_WITHIN

    found = [f"origin: {error}" for error in remote.get("errors", [])]
    for branch in remote.get("branches", []):
        if branch.startswith(TRAIN_PREFIX) and ended(branch):
            found.append(f"origin/{branch}: no open segment of the merge train has it; the engineer deletes it as "
                         "references/engineer.md, \"Periodic report\", says")
        reason = why(branch)
        if reason is not None:
            found.append(f"origin/{branch}: {reason}; delete the branch once its content is on the target branch")
    for pull in remote.get("pull_requests", []):
        reason = why(pull["head"])
        if reason is not None:
            found.append(f"pull request #{pull['number']} on {pull['head']}: {reason}; close it")
    return found


def read_session(directory, now, since):
    """One session's ledger: everything open, and the history the window needs, no archived entry."""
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
    archive = directory / "archive"
    history = None
    if archive.is_dir():
        held = session.get("decisions") if isinstance(session, dict) else None
        history, found = read_history(archive, f"{directory.name}/archive", since,
                                      len(held) if isinstance(held, list) else 0)
        problems += found
    problems += future_times(directory.name, session, entries, now)
    return {"dir": directory.name, "session": session, "entries": entries, "archived": [], "history": history,
            "problems": problems, "activity": activity(session, entries, now)}


def read_archived(ledgers, since):
    """Read into each session the archived entries the page needs, and no other.

    ledgers pairs each session's directory with what read_session made of it. Needed
    are the entries written at or after since (a file last modified before it is not
    read), and however old: an entry with the issue of an open entry, the task of an
    open unit, and the units of every task open or read.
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
            if entry is not None and (parse_time(entry.get("updated")) is None
                                      or parse_time(entry.get("updated")) >= since):
                found[index][path.name] = entry

    sessions = [session for _, session in ledgers]
    named = {issue_of(e.get("issue")) for s in sessions for e in s["entries"]}
    named |= {issue_of(e.get("task")) for s in sessions for e in s["entries"] if e.get("kind") == "unit"}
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
    """Collect every session's ledger under <project>/.workflow/ledgers/, and its merge train."""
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
    by_train = any(entry.get("landing") == "train" for s in sessions for entry in s["entries"])
    targets, train_error = train_targets(project, now, by_train)
    segments = None if train_error else segment_branches(
        [(train["status"], train["error"]) for train in targets.values()])
    return {
        "project": project.name,
        "generated": now.isoformat(timespec="seconds"),
        "window_days": WINDOW.days,
        "sessions": sessions,
        "trains": dict(trains(sessions), targets=targets),
        "merge_train_error": train_error,
        "remote": remote_leftovers(sessions, remote(), segments, now) if remote else [],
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
        merged["projects"].append({"label": label, "repository": repository,
                                   "merge_train_error": data.get("merge_train_error")})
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

    remotes = None if args.trains else [lambda project=project: remote_state(project) for project in projects]
    data = load_all(projects, remotes=remotes)
    if args.trains:
        errors = [{"project": p["label"], "error": p["merge_train_error"]}
                  for p in data["projects"] if p["merge_train_error"]]
        print(json.dumps(dict(data["trains"], errors=errors), ensure_ascii=False, indent=2))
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
