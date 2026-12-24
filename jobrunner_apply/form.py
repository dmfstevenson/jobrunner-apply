"""Open a job form in a normal browser window and fill in what the person has already told us.

There is no code here that presses Submit, Next or Enter, solves a robot check, or ticks a promise.
The only things it can do to a page: type in a box, pick from a list, choose a round button, attach a file.
"""
import os
import pathlib
import queue
import re
import shutil
import threading
from urllib.parse import urlsplit

from . import answers, store

HERE = pathlib.Path(__file__).resolve().parent
FIELDS = (HERE / "fields.js").read_text(encoding="utf-8")
CAPTCHA = re.compile(r"challenges\.cloudflare\.com|hcaptcha\.com/captcha|recaptcha/(?:api2|enterprise)/bframe")
# These sites' own rules restrict automated tools. We never touch their pages; the app shows copy buttons instead. See docs/SITES.md.
OFF_LIMITS = [
    (r"(?:^|\.)linkedin\.[a-z.]+$|^lnkd\.in$", "LinkedIn"), (r"(?:^|\.)indeed\.[a-z.]+$", "Indeed"),
    (r"(?:^|\.)(?:seek|jobstreet|jobsdb)\.[a-z.]+$", "SEEK"), (r"^my\.greenhouse\.(?:io|com)$", "MyGreenhouse accounts"),
]
WAIT = 5000


# A button inside a form sends it unless the page says otherwise, so we never click one of those.
SENDS = "e => { const b = e.closest('button,input,a'); return !!b && ((b.type === 'submit' && !!b.form) || (b.tagName === 'A' && !!b.href)); }"


class Problem(Exception):
    """Something the person should read. The text is shown to them as it is."""


def off_limits(url):
    host = (urlsplit(url).hostname or "").lower()
    return next((name for pattern, name in OFF_LIMITS if re.search(pattern, host)), None)


class Window:
    """The browser window. All of its work happens on one thread, in the order it was asked for."""

    def __init__(self, headless=False):
        self.headless, self.jobs, self.thread = headless, queue.Queue(), None
        self.play = self.context = self.page = None
        self.shown = {}

    def do(self, work, *args):
        if self.thread is None:
            self.thread = threading.Thread(target=self._run, daemon=True)
            self.thread.start()
        done = queue.Queue()
        self.jobs.put((work, args, done))
        ok, result = done.get()
        if ok:
            return result
        raise result

    def _run(self):
        while True:
            work, args, done = self.jobs.get()
            try:
                done.put((True, work(*args)))
            except Exception as error:
                done.put((False, error))

    # Everything below runs on the window's own thread.

    def _launch(self, call, **extra):
        """Use the person's own Chrome or Edge if there is one, so most people have nothing more to download."""
        from playwright.sync_api import Error
        own = os.environ.get("JOBRUNNER_BROWSER")
        others = [shutil.which(n) for n in ("brave", "brave-browser", "chromium", "chromium-browser")]
        others += [p for p in ("/Applications/Brave Browser.app/Contents/MacOS/Brave Browser", "/Applications/Chromium.app/Contents/MacOS/Chromium",
                               r"C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe") if os.path.exists(p)]
        tries = [{"executable_path": own}] if own else [{"channel": "chrome"}, {"channel": "msedge"}] + [{"executable_path": p} for p in others if p] + [{}]
        last = ""
        for choice in tries:
            try:
                return call(**choice, **extra)
            except Error as error:
                last = str(error)
        if "Executable doesn't exist" in last or "not found" in last:
            raise Problem("We couldn't find Chrome, Edge, Brave or Chromium on this computer. Install one of them, then try again.")
        raise Problem("The browser window wouldn't open. If one from earlier is still open, close it and try again.")

    def _playwright(self):
        if self.play is None:
            from playwright.sync_api import sync_playwright
            self.play = sync_playwright().start()
        return self.play

    def _open(self, url):
        name = off_limits(url)
        if name:
            raise Problem("%s has rules against tools like this one, so we don't touch its pages. Use the copy buttons and paste your answers in yourself." % name)
        if urlsplit(url).scheme not in ("http", "https"):
            raise Problem("That doesn't look like a web address. It should start with https://")
        from playwright.sync_api import Error
        for attempt in (1, 2):
            try:
                if self.context is None:
                    self.context = self._launch(self._playwright().chromium.launch_persistent_context, headless=self.headless,
                                                user_data_dir=str(store.folder() / "browser"), no_viewport=not self.headless)
                    self.context.on("close", self._closed)
                pages = [p for p in self.context.pages if not p.is_closed()]
                self.page = pages[0] if len(pages) == 1 and pages[0].url == "about:blank" else self.context.new_page()
                break
            except Error:
                self._closed()
                if attempt == 2:
                    raise Problem("The browser window wouldn't open. Please try again.")
        try:
            self.page.goto(url, wait_until="domcontentloaded", timeout=45000)
        except Error:
            raise Problem("That page didn't open. Check the address and your internet connection.")
        name = off_limits(self.page.url)   # a short link can lead somewhere we don't go
        if name:
            self.page.goto("about:blank")
            raise Problem("That link leads to %s, which has rules against tools like this one. Open it in your usual browser and use the copy buttons." % name)
        self.page.bring_to_front()
        return {"title": self.page.title(), "url": self.page.url}

    def _closed(self, *_):
        self.context = self.page = None

    def _still_open(self):
        # Closing the window is only noticed when we next talk to it, so ask.
        try:
            pages = self.context.pages if self.context else []
            for page in pages:
                page.title()
            if self.context and not self.context.pages:
                self.context.close()
        except Exception:
            self.context = self.page = None
        return self.context is not None

    def _tabs(self):
        """The tabs still open, newest first: job sites often open the form in another one."""
        pages = [p for p in self.context.pages if not p.is_closed()] if self.context else []
        if not pages:
            raise Problem("The form window is closed. Open the form again first.")
        allowed = [p for p in reversed(pages) if not off_limits(p.url)]
        if not allowed:
            raise Problem("The form window is on %s now. We don't touch pages there. Use the copy buttons instead." % off_limits(pages[-1].url))
        return allowed

    def _scan_newest(self):
        """The newest tab that has questions on it, so an open privacy page doesn't get in the way."""
        tabs = self._tabs()
        for page in tabs:
            rows = self._scan(page)
            if rows:
                self.page = page
                return page, rows
        self.page = tabs[0]
        return tabs[0], []

    def _frames(self, page):
        return [f for f in page.frames if not CAPTCHA.search(f.url or "") and not off_limits(f.url or "") and not (f.url or "").startswith("chrome-extension:")]

    def _scan(self, page):
        rows, self.shown = [], {}
        for number, frame in enumerate(self._frames(page)):
            try:
                found = frame.evaluate(FIELDS)
            except Exception:
                continue
            for row in found:
                row["key"] = "%d:%s" % (number, row["key"])
                self.shown[row["key"]] = (frame, row)
                rows.append(row)
        return rows

    def _robot_check(self, page):
        for frame in page.frames:
            if CAPTCHA.search(frame.url or ""):
                try:
                    if frame.frame_element().is_visible() and (frame.frame_element().bounding_box() or {}).get("height", 0) > 60:
                        return True
                except Exception:
                    pass
        return False

    def _put(self, frame, row, value):
        """Set one field, then read it back. Returns an empty string, or what went wrong."""
        from playwright.sync_api import Error
        spot = lambda key: frame.locator('[data-jr="%s"]' % key).first
        try:
            if row["kind"] == "text":
                spot(row["key"].split(":")[1]).fill(value, timeout=WAIT)
            elif row["kind"] == "file":
                spot(row["key"].split(":")[1]).set_input_files(value, timeout=WAIT)
                return ""
            elif row["kind"] in ("select", "radio"):
                choice = answers.pick(row["options"], value)
                if not choice:
                    return "None of the choices here clearly matches \u201c%s\u201d. Please pick one yourself." % value
                if row["kind"] == "select":
                    spot(row["key"].split(":")[1]).select_option(label=choice, timeout=WAIT)
                else:
                    button = spot(row["keys"][row["options"].index(choice)])
                    button.check(timeout=WAIT, force=not button.is_visible())
                    if not button.is_checked():
                        return "This one wouldn't take the answer. Please pick it in the form."
                row["chosen"] = choice
            elif row["kind"] == "list":
                box = spot(row["key"].split(":")[1])
                if box.evaluate(SENDS):
                    return "This button could send the form, so we left it alone. Please do this one yourself."
                box.click(timeout=WAIT)
                frame.wait_for_timeout(400)
                seen = lambda: [t.strip() for t in frame.locator("[role=option]:visible").all_inner_texts()]
                choice = answers.pick(seen(), value)
                if not choice and box.evaluate("e => e.tagName === 'INPUT' && !e.readOnly"):
                    box.fill(value, timeout=WAIT)
                    frame.wait_for_timeout(900)
                    choice = answers.pick(seen(), value)
                if not choice:
                    if box.evaluate("e => e.tagName === 'INPUT' && !e.readOnly"):
                        box.fill("", timeout=WAIT)
                    box.press("Escape")
                    return "None of the choices here clearly matches \u201c%s\u201d. Please pick one yourself." % value
                option = frame.get_by_role("option", name=choice, exact=True).first
                if option.evaluate(SENDS):
                    return "This button could send the form, so we left it alone. Please do this one yourself."
                option.click(timeout=WAIT)
                frame.wait_for_timeout(200)
                stayed = box.evaluate("(e, want) => { if ((e.value || '').includes(want)) return true; for (let i = 0; i < 4 && e; i++, e = e.parentElement) if (!e.querySelector('[role=option]') && (e.innerText || '').includes(want)) return true; return false; }", choice)
                row["chosen"] = choice
                return "" if stayed else "We picked \u201c%s\u201d but couldn't see it stay there. Please check it in the form." % choice
            else:
                return "Please do this one in the form."
            if row["kind"] == "text":
                now = spot(row["key"].split(":")[1]).input_value(timeout=WAIT)
                strip = lambda s: re.sub(r"[\s().-]", "", s).lower()
                if strip(now) != strip(value) and not strip(now).endswith(strip(value)[-8:]):
                    return "The form changed this to \u201c%s\u201d. Please check it." % now[:80]
        except Error:
            return "This one wouldn't take the answer. Please do it in the form."
        return ""

    def _fill(self, resume, letter, only):
        page, rows = self._scan_newest()
        if only is not None and urlsplit(page.url).netloc not in only:
            raise Problem("The person hasn't filled in a page on this site yet. Ask them to press \u201cFill this page\u201d in the app.")
        before = [r["label"] for r in rows]
        profile, extra = store.load(), ""
        for row, found in zip(rows, answers.decide(rows, profile)):
            row["state"], row["why"], row["remember"], row["asked"] = "blank", "", answers.can_remember(row["label"]) and answers.keep(row, " "), answers.norm(row["label"])
            if row["value"]:
                row["state"], row["why"] = "already", "This was already filled in, so we left it alone."
                continue
            if row["kind"] == "password":
                row["state"], row["why"] = "yours", "Type passwords in the form yourself."
                continue
            if row["kind"] == "checkbox":
                row["state"], row["why"] = "yours", "We never tick boxes. Read it, then decide."
                continue
            if row["kind"] == "file":
                hint = row.get("hint", "").lower()
                first = [w for w in ("cover", "resume", "r\u00e9sum\u00e9", "cv") if re.search(r"\b%s" % w, row["label"].lower() or hint)] or [w for w in ("cover", "resume", "r\u00e9sum\u00e9", "cv") if re.search(r"(?<![a-z])%s" % w, hint)]
                path, source = (letter, "The letter you made for this job") if first[:1] == ["cover"] else (resume, "Your resume from here") if first else (None, "")
                if not path:
                    row["why"] = "We couldn't tell which file goes here, or you haven't made it yet."
                    continue
                trouble = self._put(*self.shown[row["key"]], path)
                row.update(state="problem", why=trouble) if trouble else row.update(state="filled", value=pathlib.Path(path).name, why=source)
                continue
            if found["value"] is None:
                row["state"], row["why"] = "yours" if found["yours"] else "blank", found["why"]
                continue
            frame, _ = self.shown[row["key"]]
            trouble = self._put(frame, row, found["value"])
            row.update(state="problem", why=trouble) if trouble else row.update(state="filled", value=row.get("chosen") or found["value"], why=found["why"])
        if [r["label"] for r in self._scan(page)] != before:
            extra = "The questions changed while we were filling this in. Check each answer against its question. "
        if self._robot_check(page):
            extra += "There's a robot check on this page. Do that part yourself."
        return {"title": page.title(), "url": page.url, "rows": rows, "note": extra}

    def _answer(self, key, value, label):
        # Read the page again first. A form can move its questions around, and an answer must never land on the wrong one.
        old = [r["label"] for _, r in self.shown.values()]
        self._scan_newest()
        same = [k for k, (_, r) in self.shown.items() if r["label"] == label]
        if len(same) > 1 and [r["label"] for _, r in self.shown.values()] == old:
            same = [k for k in same if k == key]
        if len(same) != 1 or not label:
            raise Problem("The page has changed since we read it. Press \u201cFill this page\u201d again.")
        frame, row = self.shown[same[0]]
        if answers.private(row["label"]):
            raise Problem("Please answer that one in the form itself.")
        trouble = self._put(frame, row, value)
        if trouble:
            raise Problem(trouble)
        return row

    def _read(self):
        page, rows = self._scan_newest()
        for row in rows:
            row["private"] = answers.private(row["label"])
        return {"title": page.title(), "url": page.url, "rows": rows}

    def _pdf(self, html, path, paper):
        browser = self._launch(self._playwright().chromium.launch, headless=True)
        try:
            page = browser.new_page()
            page.set_content(html, wait_until="load")
            page.pdf(path=str(path), format=paper, margin={"top": "14mm", "bottom": "14mm", "left": "16mm", "right": "16mm"})
        finally:
            browser.close()
        return str(path)

    def open(self, url):
        return self.do(self._open, url)

    def fill(self, resume=None, letter=None, only=None):
        return self.do(self._fill, resume, letter, only)

    def answer(self, key, value, label):
        return self.do(self._answer, key, value, label)

    def still_open(self):
        return self.thread is not None and self.do(self._still_open)

    def read(self):
        return self.do(self._read)

    def pdf(self, html, path, paper="A4"):
        return self.do(self._pdf, html, path, paper)
