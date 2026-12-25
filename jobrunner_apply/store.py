"""Where a person's details are kept: one folder on their own computer, outside this project."""
import hashlib
import datetime
import json
import os
import pathlib
import re
import secrets
import shutil
import sys
import threading
import time
import urllib.parse

LOCK = threading.RLock()


def folder():
    chosen = os.environ.get("JOBRUNNER_DATA")
    if chosen:
        base = pathlib.Path(chosen)
    elif sys.platform == "win32":
        base = pathlib.Path(os.environ.get("APPDATA", pathlib.Path.home())) / "jobrunner-apply"
    elif sys.platform == "darwin":
        base = pathlib.Path.home() / "Library" / "Application Support" / "jobrunner-apply"
    else:
        base = pathlib.Path(os.environ.get("XDG_DATA_HOME") or pathlib.Path.home() / ".local/share") / "jobrunner-apply"
    base.mkdir(parents=True, exist_ok=True, mode=0o700)
    return base


def blank():
    return {
        "version": 1, "sample": False, "confirmed": False, "resume_text": "",
        "contact": {"name": "", "email": "", "phone": "", "last": "", "address": "", "city": "", "state": "", "postcode": "",
                    "country": "", "linkedin": "", "website": ""},
        "summary": "", "jobs": [], "skills": [], "education": [],
        "common": {}, "work_countries": [], "remembered": [],
        "wants": {"titles": "", "places": "", "remote": "any", "pay": "", "fill_pay": False, "avoid": "", "paper": "A4", "attach": "new"},
        "applications": [], "sites": {}, "tracker": "", "tidy": {"when": "three", "since": 0, "number": 2, "unit": "days"}, "helper": False, "own_file": "", "draft": {},
    }


def load():
    with LOCK:
        path = folder() / "profile.json"
        data = blank()
        if path.exists():
            saved = json.loads(path.read_text(encoding="utf-8"))
            for key, value in saved.items():
                if isinstance(value, dict) and isinstance(data.get(key), dict):
                    data[key].update(value)
                else:
                    data[key] = value
        return data


def save(data):
    with LOCK:
        path = folder() / "profile.json"
        temp = path.with_suffix(".tmp")
        temp.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
        if os.name == "posix":
            temp.chmod(0o600)
        temp.replace(path)


def keep_old():
    """Put a copy of the details aside before something replaces them."""
    path = folder() / "profile.json"
    if path.exists():
        shutil.copy2(path, path.with_suffix(".bak"))


def from_backup(found):
    """Read a backup file. Anything that isn't the right shape is refused, because one bad entry could stop the app opening."""
    start = blank()

    def want(ok):
        if not ok:
            raise ValueError("bad backup")

    def like(value, plan):
        want(type(value) is type(plan))
        if isinstance(plan, dict) and plan:
            for k, v in plan.items():
                if k in value:
                    like(value[k], v)
        if isinstance(plan, list) and plan:
            for item in value:
                like(item, plan[0])
                if isinstance(plan[0], dict):
                    for k, v in plan[0].items():
                        item.setdefault(k, type(v)())
    want(isinstance(found, dict) and found.get("version") == 1)
    pair = [{"question": "", "answer": ""}]
    lists = {"jobs": [{"title": "", "company": "", "dates": "", "points": [{"text": "", "ok": False}]}], "skills": [""], "education": [""], "work_countries": [""], "remembered": pair,
             "applications": [{k: "" for k in ("company", "role", "url", "found", "ad", "date", "letter", "status")} | {"chased": False, "tidied": False, "answers": pair}]}
    data = {k: found.get(k, v) for k, v in start.items()}
    like(data, {**start, **lists})
    want(all(isinstance(v, str) for k in ("contact", "common") for v in data[k].values()) and all(re.fullmatch(r"\d{4}-\d\d-\d\d", a["date"]) for a in data["applications"]))
    for k, v in start.items():
        if isinstance(v, dict):
            data[k] = {**v, **data[k]}
    data["helper"] = False
    resume_version(data)
    return data


def key():
    """The code that lets the browser button talk to this app. Made once, kept in the same private folder."""
    path = folder() / "button-key.txt"
    if not path.exists():
        path.touch(mode=0o600)
        path.write_text(secrets.token_urlsafe(24), encoding="utf-8")
    return path.read_text(encoding="utf-8").strip()


def files():
    path = folder() / "files"
    path.mkdir(exist_ok=True)
    return path


def delete_everything():
    """Remove only what this program made, never the whole folder a person may have pointed it at."""
    with LOCK:
        base = folder()
        for name in ("profile.json", "profile.tmp", "profile.bak", "button-key.txt"):   # running.json goes when the app closes
            (base / name).unlink(missing_ok=True)
        for name in ("files", "browser"):
            shutil.rmtree(base / name, ignore_errors=True)


def resume_version(profile):
    """Changes whenever something on the resume changes, so the app can tell which job sites have an old one."""
    parts = [profile["contact"], profile["summary"], profile["skills"], profile["education"],
             [[j.get("title"), j.get("company"), j.get("dates"), [p["text"] for p in j.get("points", []) if p.get("ok")]] for j in profile["jobs"]]]
    return hashlib.sha256(json.dumps(parts, sort_keys=True).encode()).hexdigest()[:12]


TIDY = {"each": (1, 0), "three": (3, 0), "hour": (1, 3600), "day": (1, 86400), "week": (1, 604800), "off": None}   # how many jobs, and how many seconds
UNITS = {"jobs": 0, "hours": 3600, "days": 86400}


def tidy(profile):
    """Which sent jobs may have emails to put away, and whether it's time. We never look in the inbox: this only writes a search the person can open."""
    waiting = [a for a in profile["applications"] if not a.get("tidied")]
    mine, many = profile["tidy"], max(1, profile["tidy"]["number"])
    plan = TIDY.get(mine["when"], TIDY["three"])
    if mine["when"] == "custom":
        plan = (many, 0) if mine["unit"] == "jobs" else (1, many * UNITS.get(mine["unit"], 86400))
    due = bool(plan and waiting) and len(waiting) >= plan[0] and time.time() - profile["tidy"]["since"] >= plan[1]
    names = list(dict.fromkeys(n for n in (" ".join(re.sub(r"[^\w&.' -]", " ", a["company"]).split()) for a in waiting) if n))[:20]
    days = (datetime.date.today() - min((datetime.date.fromisoformat(a["date"]) for a in waiting), default=datetime.date.today())).days + 2
    search = "in:inbox newer_than:%dd {%s} {application applying applied candidate}" % (days, " ".join('"%s"' % n for n in names)) if names else ""
    return {"due": due, "how_often": {k: mine[k] for k in ("when", "number", "unit")}, "waiting": [{k: a[k] for k in ("company", "role", "date")} for a in waiting], "search": search,
            "gmail": "https://mail.google.com/mail/#search/" + urllib.parse.quote(search, safe="") if search else ""}


def tidied(profile, count):
    """Mark the oldest ones as done. A job sent while the person was tidying stays on the list."""
    waiting = [a for a in profile["applications"] if not a.get("tidied")]
    for a in waiting[max(0, len(waiting) - count):]:
        a["tidied"] = True
    profile["tidy"]["since"] = int(time.time())


def shareable(profile):
    """The facts an assistant gets, with the person's name and contact details taken out of the wording."""
    hide = [re.escape(v) for k, v in profile["contact"].items() if v and k in ("name", "email", "phone", "address", "linkedin", "website")]
    hide += [r"\b%s\b" % re.escape(w) for w in profile["contact"]["name"].split() if len(w) > 2]
    hide += [r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", r"(?<![\w/])\+?\(?\d[\d ().-]{7,17}\d(?![\w/])"]
    # Years like "2019 - 2022" look a little like a phone number, so they stay.
    tidy = lambda t: re.sub("|".join(hide), lambda m: m.group(0) if re.fullmatch(r"(?:19|20)\d\d\W+(?:19|20)\d\d", m.group(0)) else "[removed]", t, flags=re.I)
    return [{"text": tidy(f["text"]), "from": tidy(f["from"])} for f in facts(profile)]


def facts(profile):
    """Every line the person has said is true, with where it came from."""
    out = []
    for job in profile["jobs"]:
        where = job.get("company") or job.get("title") or "your resume"
        head = ", ".join(x for x in (job.get("title"), job.get("company"), job.get("dates")) if x)
        if head:
            out.append({"text": head, "from": where})
        out += [{"text": p["text"], "from": where} for p in job.get("points", []) if p.get("ok")]
    out += [{"text": s, "from": "your skills"} for s in profile["skills"]]
    out += [{"text": s, "from": "your education"} for s in profile["education"]]
    if profile["summary"]:
        out.append({"text": profile["summary"], "from": "your summary"})
    return out
