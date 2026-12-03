#!/usr/bin/env python3
"""Show every session's ledger under a project on one page.

    ledger_dashboard.py <project root>            write .workflow/dashboard.html
    ledger_dashboard.py <project root> --serve    serve a page that rereads the ledgers
    ledger_dashboard.py <project root> --serve --host <address>
                                                  serve on another address than 127.0.0.1

The script only reads the ledgers. The format it checks is the one defined in
references/ledger.md.
"""

import argparse
import datetime
import http.server
import json
import pathlib
import socket
import sys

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

# Items archived under schema 3 keep their earlier shape; only archive/history.json may hold them.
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
    "waiting_for": (str, type(None)),
    "owed_by_me": (list,),
    "owed_to_me": (list,),
    "returned_items": (list,),
    "updated": (str,),
}

SCHEMA_VERSION = 4
# Files in archive/ are never rewritten, so those written under schema 3 stay valid there.
ARCHIVE_SCHEMA_VERSIONS = {3, SCHEMA_VERSION}

ALLOWED = {
    "schema_version": {SCHEMA_VERSION},
    "role": {"architect", "engineer"},
    "interaction": {"interactive", "unattended"},
    "kind": {"task", "unit"},
    "mode": {"local", "hosted"},
    "landing": {"train", "platform"},
    "plan_status": {"unwritten", "drafting", "outline only", "written not dispatched", "dispatched"},
    "status": {
        "queued not started", "implementing", "in review", "fixing",
        "approved", "on the train", "merged", "cleaned up",
    },
}


def check(obj, fields, where, archived=False):
    """Return the ways in which obj departs from the fixed format.

    archived admits what archive/ may still hold from schema 3.
    """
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
        elif name in ALLOWED and value is not None and value not in ALLOWED[name]:
            problems.append(f"{where}: field `{name}` has the value {value!r}, which is not allowed")
    for name in obj:
        if name not in fields:
            problems.append(f"{where}: unknown field `{name}`")
    for name, keys in ITEM_FIELDS.items():
        if name in fields and isinstance(obj.get(name), list):
            for index, item in enumerate(obj[name]):
                if not isinstance(item, dict):
                    problems.append(f"{where}: `{name}[{index}]` is not an object")
                    continue
                shape = LEGACY_ITEM_FIELDS[name] if archived and "context" not in item else keys
                missing = [key for key in shape if key not in item]
                if missing:
                    problems.append(f"{where}: `{name}[{index}]` lacks {', '.join(missing)}")
                elif "options" in shape and not (
                        isinstance(item["options"], list) and len(item["options"]) >= 2
                        and all(isinstance(option, str) for option in item["options"])):
                    problems.append(f"{where}: `{name}[{index}].options` is not a list of at least two options")
    return problems


def read_json(path, where):
    try:
        return json.loads(path.read_text(encoding="utf-8")), []
    except (OSError, ValueError) as error:
        return None, [f"{where}: cannot be read as JSON ({error})"]


def read_entries(directory, label, skip=(), archived=False):
    """Read and check the entry files in one directory."""
    entries, problems = [], []
    for path in sorted(directory.glob("*.json")):
        if path.name == "session.json" or path.name in skip:
            continue
        where = f"{label}/{path.name}"
        entry, found = read_json(path, where)
        problems += found
        if entry is None:
            continue
        problems += check(entry, ENTRY_FIELDS, where, archived)
        if isinstance(entry, dict):
            if str(entry.get("issue")) != path.stem:
                problems.append(f"{where}: `issue` differs from the file name")
            entries.append(entry)
    return entries, problems


def load(project):
    """Collect every session's ledger under <project>/.workflow/ledgers/."""
    root = project / ".workflow" / "ledgers"
    sessions = []
    if root.is_dir():
        for directory in sorted(p for p in root.iterdir() if p.is_dir()):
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
            archived, history = [], None
            if archive.is_dir():
                archived, found = read_entries(archive, f"{directory.name}/archive", skip={"history.json"},
                                                 archived=True)
                problems += found
                history_file = archive / "history.json"
                if history_file.is_file():
                    where = f"{directory.name}/archive/history.json"
                    history, found = read_json(history_file, where)
                    problems += found
                    if history is not None:
                        problems += check(history, HISTORY_FIELDS, where, archived=True)
                        if not isinstance(history, dict):
                            history = None
            sessions.append({"dir": directory.name, "session": session, "entries": entries,
                             "archived": archived, "history": history, "problems": problems})
    return {
        "project": project.name,
        "generated": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        "sessions": sessions,
    }


def page(data=None):
    """The dashboard page, with the data embedded when given."""
    template = TEMPLATE.read_text(encoding="utf-8")
    if data is None:
        return template
    # "</" is escaped so that a string in the data cannot close the script element.
    embedded = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    return template.replace(PLACEHOLDER, embedded)


def serve(project, host, port):
    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path in ("/", "/index.html"):
                body, kind = page().encode("utf-8"), "text/html; charset=utf-8"
            elif self.path.split("?")[0] == "/data.json":
                body = json.dumps(load(project), ensure_ascii=False).encode("utf-8")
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
    print(f"Ledger dashboard for {project} at http://{shown}:{server.server_address[1]}/", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("project", nargs="?", default=".", help="the project root (default: the current directory)")
    parser.add_argument("--serve", action="store_true", help="serve a page that rereads the ledgers every few seconds")
    parser.add_argument("--host", default="127.0.0.1", help="address for --serve to bind (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=3120, help="port for --serve (default: 3120; 0 picks a free one)")
    parser.add_argument("--output", help="where to write the snapshot (default: <project>/.workflow/dashboard.html)")
    args = parser.parse_args()

    project = pathlib.Path(args.project).resolve()
    if not project.is_dir():
        sys.exit(f"{project} is not a directory")
    if args.serve:
        serve(project, args.host, args.port)
        return

    data = load(project)
    output = pathlib.Path(args.output).resolve() if args.output else project / ".workflow" / "dashboard.html"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(page(data), encoding="utf-8")
    problems = sum(len(s["problems"]) for s in data["sessions"])
    entries = sum(len(s["entries"]) for s in data["sessions"])
    print(f"Wrote {output}: {len(data['sessions'])} sessions, {entries} entries, {problems} format problems")


if __name__ == "__main__":
    main()
