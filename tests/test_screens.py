"""Open every screen as the made-up person and make sure nothing is blank or broken."""
import os
import sys
import threading
import unittest

import test_app  # noqa: F401  sets a private folder for the tests

sys.path.insert(0, str(test_app.ROOT / "tools"))
import check_words  # noqa: E402
from jobrunner_apply import server  # noqa: E402


class Screens(unittest.TestCase):
    def test_plain_words(self):
        self.assertEqual(check_words.problems(), [])

    def test_every_screen(self):
        from playwright.sync_api import sync_playwright
        app, web = server.start(0, headless=True)
        threading.Thread(target=web.serve_forever, daemon=True).start()
        app.use_sample({})
        self.addCleanup(web.shutdown)
        with sync_playwright() as p:
            app.window.play = p
            browser = app.window._launch(p.chromium.launch, headless=True)
            app.window.play = None
            page, faults = browser.new_page(), []
            page.on("pageerror", lambda e: faults.append(str(e)))
            page.on("console", lambda m: faults.append(m.text) if m.type == "error" else None)
            page.goto(app.link())
            page.wait_for_selector(".split")
            for button in page.get_by_role("button", name="All of these are right").all():
                button.click()
            page.get_by_role("button", name="Everything here is right").click()
            page.get_by_role("heading", name="Questions most forms ask").wait_for()
            for number in range(page.locator("#steps button").count()):
                page.locator("#steps button").nth(number).click()
                words = page.locator("main").inner_text()
                self.assertGreater(len(words), 100)
                for odd in ("null", "undefined", "[object", "NaN"):
                    self.assertNotIn(odd, words)
            app.record({"company": "Little Creek", "role": "Storeperson", "url": "", "rows": []})
            app.tidy({"when": "each"})
            page.locator("#steps button").nth(1).click()
            box = page.locator("main textarea").first
            box.fill("Half typed")
            page.evaluate("remind()")
            page.locator("#tidy button").wait_for()
            self.assertEqual(box.input_value(), "Half typed")
            page.locator("#tidy button").click()
            page.get_by_role("heading", name="Tidy your inbox").wait_for()
            self.assertIn("mail.google.com/mail/#search/", page.get_by_role("link", name="Find them in Gmail").get_attribute("href"))
            page.get_by_label("How often should we remind you?").select_option("custom")
            page.get_by_label("How many").fill("4")
            page.get_by_label("Jobs, hours or days").select_option("hours")
            page.get_by_role("button", name="Save", exact=True).click()
            page.get_by_text("Saved.").wait_for()
            if os.environ.get("JOBRUNNER_PICTURE"):
                page.screenshot(path=os.environ["JOBRUNNER_PICTURE"], full_page=True)
            page.get_by_role("button", name="Done", exact=True).click()
            page.wait_for_function("document.getElementById('tidy').hidden")
            browser.close()
        self.assertEqual(faults, [])


if __name__ == "__main__":
    unittest.main()
