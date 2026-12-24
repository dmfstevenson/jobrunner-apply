"""The app itself: a small web page that only this computer can open."""
import argparse
import base64
import csv
import datetime
import io
import json
import mimetypes
import pathlib
import re
import secrets
import sys
import webbrowser
from urllib.parse import quote
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import answers, check, documents, importer, store
from .form import Problem, Window, off_limits

WEB = pathlib.Path(__file__).resolve().parent / "web"
PAGES = {"/": "index.html", "/app.js": "app.js", "/style.css": "style.css", "/practice": "practice.html", "/practice.js": "practice.js", "/lang/es.json": "lang/es.json"}
BIGGEST = 12_000_000


class App:
    def __init__(self, headless=False):
        self.token, self.window, self.port = secrets.token_urlsafe(24), Window(headless), 0
        self.job, self.open, self.offers = {}, [], {"letter": None, "answers": {}, "job": None}

    # Each method here is something the page can ask for.

    def get(self, _):
        return {"profile": store.load(), "common": answers.COMMON, "countries": list(answers.COUNTRIES), "folder": str(store.folder()), "key": store.key(),
                "assistant": {"command": sys.executable, "args": [str(WEB.parent.parent / "assistant.py")]}}

    def import_resume(self, ask):
        text = ask.get("text") or importer.read_file(ask["name"], base64.b64decode(ask["file"]))
        if len(text.split()) < 20:
            raise Problem("We couldn't find any words in that file. It may be a scanned picture. Try the Word version, or paste the text.")
        profile, found = store.load(), importer.parse(text)
        if profile["sample"]:
            profile = store.blank()
        added = 0
        if ask.get("add"):
            added = importer.merge(profile, found)
            profile["resume_text"] = (profile["resume_text"] + "\n\n" + found["resume_text"]).strip()
        else:
            for key, value in found["contact"].items():
                if value:
                    profile["contact"][key] = value
            for key in ("summary", "jobs", "skills", "education", "resume_text"):
                profile[key] = found[key]
        if ask.get("file") and not ask.get("add") and ask["name"].lower().endswith((".pdf", ".docx")):
            profile["own_file"] = re.sub(r"[^\w .()-]+", "_", pathlib.Path(ask["name"]).name)
            (store.files() / profile["own_file"]).write_bytes(base64.b64decode(ask["file"]))
        profile["confirmed"] = False
        store.save(profile)
        return {"profile": profile, "added": added, "skipped": found.get("skipped", [])}

    def use_sample(self, _):
        profile = store.load()
        if not profile["sample"] and (profile["resume_text"] or profile["contact"]["name"]):
            raise Problem("You already have your own details here. Delete them first if you want to try the made-up person.")
        text = (WEB / "sample.txt").read_text(encoding="utf-8")
        found, profile = importer.parse(text), store.blank()
        profile["contact"].update(found.pop("contact"))
        profile.update(found, sample=True)
        profile["contact"].update(city="Ballarat", state="Victoria", country="Australia")
        store.save(profile)
        return {"profile": profile}

    def save(self, ask):
        """Save only the parts the page is allowed to change."""
        profile = store.load()
        for key in ("contact", "summary", "jobs", "skills", "education", "common", "work_countries", "wants", "confirmed", "remembered", "sites", "tracker", "helper", "draft"):
            if key in ask and type(ask[key]) is type(profile[key]):
                profile[key] = {**profile[key], **ask[key]} if isinstance(ask[key], dict) else ask[key]
        store.save(profile)
        return {"profile": profile}

    def resume(self, _):
        profile = store.load()
        if not profile["confirmed"]:
            raise Problem("Check your details first. We only use lines you've said are right.")
        return {"files": documents.make_resume(profile, self.window)}

    def read_ad(self, ask):
        self.job = {k: str(ask.get(k, "")) for k in ("company", "role", "ad", "url")}
        return check.read_ad(ask["ad"], store.load())

    def draft_letter(self, ask):
        text = check.draft_letter(store.load(), ask["role"], ask["company"], ask.get("person", ""), ask.get("why", ""), ask.get("picks", []))
        return {"text": text}

    def check_letter(self, ask):
        return check.check_letter(ask["text"], store.load(), ask.get("ad", ""))

    def letter(self, ask):
        profile = store.load()
        found = check.check_letter(ask["text"], profile, ask.get("ad", ""))
        if found["problems"]:
            raise Problem("Fix the marked problems first, then make the files.")
        return {"files": documents.make_letter(profile, self.window, ask["company"], ask["text"])}

    def file(self, ask):
        path = store.files() / pathlib.Path(ask["name"]).name
        return {"name": path.name, "file": base64.b64encode(path.read_bytes()).decode()}

    def open_form(self, ask):
        url = ask["url"].strip()
        if ask.get("practice"):
            where = (store.load()["work_countries"] or ["Australia"])[0]
            url = "http://127.0.0.1:%d/practice?country=%s" % (self.port, quote(where))
        elif "://" not in url:
            url = "https://" + url
        name = off_limits(url)
        if name:
            return {"off_limits": name}
        if store.load()["sample"] and not ask.get("practice"):
            raise Problem("You're using the made-up person. Add your own details before you open a real form.")
        return self.window.open(url)

    def fill(self, ask):
        if not store.load()["confirmed"]:
            raise Problem("Check your details first. We only use lines you've said are right.")
        base = store.files()
        if store.load()["wants"]["attach"] == "own" and store.load()["own_file"] and "resume" in ask:
            ask = {**ask, "resume": store.load()["own_file"]}
        paths = [str(base / pathlib.Path(ask[k]).name) if ask.get(k) and (base / pathlib.Path(ask[k]).name).exists() else None for k in ("resume", "letter")]
        found = self.window.fill(*paths)
        self.open = [{"question": r["label"], "choices": r["options"]} for r in found["rows"] if r["state"] in ("blank", "problem") and r["kind"] != "file" and answers.can_remember(r["label"]) and r["label"]]
        return found

    def agent_offers(self, _):
        """What the person's AI assistant has suggested. The page asks for this; nothing is used until they say so."""
        return {"offers": self.offers}

    def clear_offer(self, ask):
        self.offers[ask["what"]] = {} if ask["what"] == "answers" else None
        return {}

    def agent(self, ask):
        """Everything an AI assistant can do. It never sees contact details, and it can't confirm, change or send anything."""
        profile, name, data = store.load(), ask.get("tool"), ask.get("data") or {}
        if not profile["helper"]:
            raise Problem("The person hasn't switched on help from an assistant. They can do it in the app: Apply, then Your files, then Get help from an AI assistant.")
        if not profile["confirmed"]:
            raise Problem("The person hasn't finished checking their details in the app yet.")
        if name == "look_at_application":
            return {"job": self.job or "No job yet. The person can paste one into the app, or you can use set_job.", "facts": store.facts(profile), "open_questions": self.open,
                    "looking_for": {k: profile["wants"][k] for k in ("titles", "places", "avoid")}}
        if name == "set_job":
            self.job = {k: str(data.get(k, ""))[:40000] for k in ("company", "role", "ad", "url")}
            self.offers["job"] = self.job
            return "The job is in the app now. Ask the person to look at it."
        if name == "check_letter":
            return check.check_letter(str(data["text"]), profile, self.job.get("ad", ""))
        if name == "suggest_letter":
            found = check.check_letter(str(data["text"]), profile, self.job.get("ad", ""))
            if found["problems"]:
                raise Problem("Not passed on. Fix these first: " + " ".join(found["problems"]))
            self.offers["letter"] = str(data["text"])[:20000]
            return {"passed_on": True, "worth_fixing": found["notes"]}
        if name == "suggest_answer":
            question, value = str(data["question"]), str(data["answer"])[:5000]
            if not answers.can_remember(question) or answers.answer(question, profile)["yours"]:
                raise Problem("That question is for the person to answer themselves.")
            if answers.norm(question) not in [answers.norm(q["question"]) for q in self.open]:
                raise Problem("That isn't one of the open questions. Use look_at_application to see them.")
            found = check.check_letter(value, profile)["problems"]
            if found:
                raise Problem("Not passed on. " + " ".join(found))
            self.offers["answers"][answers.norm(question)] = {"answer": value, "because": str(data.get("because", ""))[:500]}
            return "Passed on. The person will see it in the app and decide."
        if name == "open_form":
            result = self.open_form({"url": str(data["url"])})
            return "%s has rules against tools like this one. The person has to do that form by hand." % result["off_limits"] if "off_limits" in result else result
        if name == "fill_form":
            resume = documents.safe(profile["contact"]["name"]) + "_Resume.pdf"
            rows = self.fill({"resume": resume})["rows"]
            return {"filled": sum(r["state"] in ("filled", "already") for r in rows), "left_for_the_person": [r["label"] for r in rows if r["state"] == "yours"], "open_questions": self.open}
        raise Problem("There is no tool called %s." % name)

    def answer(self, ask):
        value = str(ask["value"]).strip()
        if not value:
            raise Problem("Type an answer first.")
        question = self.window.answer(ask["key"], value)
        if ask.get("remember") and answers.can_remember(question):
            profile = store.load()
            profile["remembered"] = [r for r in profile["remembered"] if answers.norm(r["question"]) != answers.norm(question)] + [{"question": question, "answer": value}]
            store.save(profile)
        return {}

    def read_form(self, _):
        return self.window.read()

    def record(self, ask):
        """Keep a copy of what was on the form, read from the page itself."""
        profile = store.load()
        rows = [{"question": r["label"], "answer": r["value"]} for r in ask.get("rows", [])
                if r.get("kind") != "password" and not answers.private(r["label"])]
        profile["applications"].insert(0, {
            "company": ask.get("company", ""), "role": ask.get("role", ""), "url": ask.get("url", ""), "found": ask.get("found", ""), "ad": ask.get("ad", ""), "chased": False,
            "date": datetime.date.today().isoformat(), "answers": rows, "letter": ask.get("text", ""), "status": "Sent"})
        store.save(profile)
        return {"profile": profile}

    def applied_before(self, ask):
        """Has this job been applied for already? Same company, and the same title or web address."""
        flat = lambda t: "".join(c for c in (t or "").lower() if c.isalnum())
        company, role, url = flat(ask.get("company")), flat(ask.get("role")), (ask.get("url") or "").split("?")[0].rstrip("/")
        for old in store.load()["applications"]:
            same_page = url and url == (old["url"] or "").split("?")[0].rstrip("/")
            if same_page or (company and role and company == flat(old["company"]) and role == flat(old["role"])):
                return {"before": {k: old[k] for k in ("company", "role", "date", "status")}}
        return {"before": None}

    def spreadsheet(self, _):
        """The list of applications as a file Excel and Google Sheets can open."""
        name, out = "jobs-applied-for.csv", io.StringIO()
        sheet = csv.writer(out)
        sheet.writerow(["Date", "Company", "Job", "Where it's up to", "Found on", "Web address"])
        # A cell that starts with one of these can run as a formula, so it gets a quote mark in front.
        plain = lambda t: "'" + str(t) if str(t)[:1] in ("=", "+", "-", "@", "\t", "\r") else str(t)
        for a in store.load()["applications"]:
            sheet.writerow([plain(a.get(k, "")) for k in ("date", "company", "role", "status", "found", "url")])
        (store.files() / name).write_text("\ufeff" + out.getvalue(), encoding="utf-8", newline="")
        return {"files": [name]}

    def button(self, ask):
        """The browser button sends the questions on the open page. We send back what to put in each one."""
        name, profile = off_limits(ask["url"]), store.load()
        if name:
            raise Problem("%s has rules against tools like this one, so we don't touch its pages." % name)
        if not profile["confirmed"] or profile["sample"] and "/practice" not in ask["url"]:
            raise Problem("Open the app and check your own details first.")
        out = []
        rows = [{**r, "label": str(r.get("label", ""))} for r in ask["rows"][:400]]
        for row, found in zip(rows, answers.decide(rows, profile)):
            if row.get("value"):
                out.append({"state": "already"})
            elif row["kind"] not in ("text", "select", "radio"):
                out.append({"state": "yours"})
            else:
                value = found["value"]
                if value and row["kind"] != "text":
                    value = answers.pick(row["options"], value)
                out.append({"state": "filled", "value": value} if value else {"state": "yours" if found["yours"] else "blank"})
        return {"rows": out}

    def backup(self, _):
        name = "jobrunner-backup-%s.json" % datetime.date.today().isoformat()
        (store.files() / name).write_text(json.dumps(store.load(), indent=1, ensure_ascii=False), encoding="utf-8")
        return {"files": [name]}

    def restore(self, ask):
        found = json.loads(base64.b64decode(ask["file"]))
        blank = store.blank()
        if not isinstance(found, dict) or found.get("version") != 1 or any(type(found.get(k, v)) is not type(v) for k, v in blank.items()):
            raise Problem("That isn't a backup file from this app.")
        store.save({k: found.get(k, v) for k, v in blank.items()})
        return {"profile": store.load()}

    def set_status(self, ask):
        profile = store.load()
        profile["applications"][int(ask["row"])]["status"] = str(ask["status"])[:40]
        if ask.get("chased"):
            profile["applications"][int(ask["row"])]["chased"] = True
        store.save(profile)
        return {"profile": profile}

    def delete_everything(self, ask):
        if ask.get("sure") != "delete":
            raise Problem("Nothing was deleted.")
        if self.window.context is not None:
            raise Problem("Close the form window first, then try again.")
        store.delete_everything()
        return {"profile": store.load()}


ACTIONS = ("get", "import_resume", "use_sample", "save", "resume", "read_ad", "draft_letter", "check_letter", "letter", "file",
           "open_form", "fill", "answer", "read_form", "record", "applied_before", "agent_offers", "clear_offer", "spreadsheet", "backup", "restore", "set_status", "delete_everything")


def handler(app):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def local(self):
            """Only answer pages opened from this computer, so another website can't talk to the app."""
            return self.headers.get("Host", "") in ("127.0.0.1:%d" % app.port, "localhost:%d" % app.port)

        def reply(self, code, body, kind="application/json"):
            self.send_response(code)
            self.send_header("Content-Type", kind + "; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            name = PAGES.get(self.path.split("?")[0])
            if not self.local() or not name:
                return self.reply(404, b"Not found", "text/plain")
            body = (WEB / name).read_bytes()
            if name == "index.html":
                body = body.replace(b"{{token}}", app.token.encode())
            self.reply(200, body, mimetypes.guess_type(name)[0] or "text/plain")

        def do_POST(self):
            action, size = self.path.removeprefix("/do/"), int(self.headers.get("Content-Length") or 0)
            allowed = action in ACTIONS and secrets.compare_digest(self.headers.get("X-Token", ""), app.token)
            allowed = allowed or action in ("button", "agent") and secrets.compare_digest(self.headers.get("X-Key", ""), store.key())
            if not self.local() or not allowed or size > BIGGEST:
                return self.reply(403, b'{"error": "That request was refused. Reload the page and try again."}')
            try:
                result = getattr(app, action)(json.loads(self.rfile.read(size) or b"{}"))
                if "profile" in result:
                    result["resume_version"] = store.resume_version(result["profile"])
                self.reply(200, json.dumps(result).encode())
            except (Problem, ValueError) as error:
                known = isinstance(error, Problem) or str(error).startswith("We can read")
                self.reply(400, json.dumps({"error": str(error) if known else "We couldn't read that. Check it and try again."}).encode())
            except Exception as error:
                print("Problem in %s: %r" % (action, error), file=sys.stderr)
                self.reply(500, json.dumps({"error": "Something went wrong on our side. Your details are safe. Try again, and if it keeps happening, tell us what you clicked."}).encode())
    return Handler


def start(port=8765, headless=False):
    app = App(headless)
    try:
        server = ThreadingHTTPServer(("127.0.0.1", port), handler(app))
    except OSError:
        server = ThreadingHTTPServer(("127.0.0.1", 0), handler(app))
    app.port = server.server_address[1]
    return app, server


def main():
    parser = argparse.ArgumentParser(prog="jobrunner-apply", description="A job application helper that runs on your own computer.")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true", help="don't open the page for me")
    args = parser.parse_args()
    app, server = start(args.port)
    (store.folder() / "running.json").write_text(json.dumps({"port": app.port}), encoding="utf-8")
    url = "http://127.0.0.1:%d/" % app.port
    print("jobrunner-apply is running at %s\nLeave this window open while you use it. Press Ctrl+C to stop." % url)
    if not args.no_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
