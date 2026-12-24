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
            page.goto("http://127.0.0.1:%d/" % app.port)
            page.wait_for_selector(".split")
            for button in page.get_by_role("button", name="All of these are right").all():
                button.click()
            page.get_by_role("button", name="Everything I ticked is true").click()
            page.get_by_role("heading", name="Questions most forms ask").wait_for()
            for number in range(page.locator("#steps button").count()):
                page.locator("#steps button").nth(number).click()
                words = page.locator("main").inner_text()
                self.assertGreater(len(words), 100)
                for odd in ("null", "undefined", "[object", "NaN"):
                    self.assertNotIn(odd, words)
            browser.close()
        self.assertEqual(faults, [])


if __name__ == "__main__":
    unittest.main()
