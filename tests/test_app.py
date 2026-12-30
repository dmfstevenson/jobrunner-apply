"""Run with: python -m unittest discover tests"""
import base64
import http.server
import datetime
import json
import time
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request

HOME = tempfile.TemporaryDirectory()
os.environ["JOBRUNNER_DATA"] = HOME.name
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import find_jobs  # noqa: E402
from jobrunner_apply import answers, check, form, importer, server, store  # noqa: E402

SAMPLE = (ROOT / "jobrunner_apply/web/sample.txt").read_text(encoding="utf-8")


def person(**more):
    p = store.blank()
    found = importer.parse(SAMPLE)
    p["contact"].update(found.pop("contact"))
    p.update(found)
    for job in p["jobs"]:
        for point in job["points"]:
            point["ok"] = True
    p.update(confirmed=True, work_countries=["Australia"], **more)
    p["common"] = {"notice": "2 weeks", "driver": "Yes"}
    return p


class Importing(unittest.TestCase):
    def test_sample(self):
        p = importer.parse(SAMPLE)
        self.assertEqual(p["contact"]["name"], "Robin Hale")
        self.assertEqual(p["contact"]["phone"], "0491 570 006")
        self.assertEqual([(j["title"], j["company"], len(j["points"])) for j in p["jobs"]],
                         [("Warehouse Team Leader", "Harbour Lane Foods", 3), ("Storeperson", "Pine & Bolt Hardware", 2)])
        self.assertFalse(any(x["ok"] for j in p["jobs"] for x in j["points"]), "nothing is true until the person ticks it")

    def test_title_and_company_on_their_own_lines(self):
        p = importer.parse("Robin Hale\n\nWork History\nDriver\nBlue Van Co\nJan 2019 to Dec 2020\n- Drove a van\n\nCook | Red Pan Cafe | 2017 - 2018\n- Cooked\n")
        self.assertEqual([(j["title"], j["company"]) for j in p["jobs"]], [("Driver", "Blue Van Co"), ("Cook", "Red Pan Cafe")])

    def test_awkward_layouts(self):
        p = importer.parse("Curriculum Vitae\nRobin Hale\n12 Example Street, Ballarat VIC 3350\n0491 570 006\n\nCareer Overview\nSix years in warehouses.\n\nWork History\n"
                           "Storeperson, Pine & Bolt Hardware, Feb '19 - Mar '22\nRan the monthly stock count.\nTrained four new starters.\n\nCook, Red Pan Cafe, 2018\nCooked breakfast.\n\nLanguages\nSpanish\n")
        self.assertEqual((p["contact"]["name"], p["contact"]["phone"]), ("Robin Hale", "0491 570 006"))
        self.assertIn("Six years", p["summary"])
        self.assertEqual([(j["title"], j["company"], len(j["points"])) for j in p["jobs"]], [("Storeperson", "Pine & Bolt Hardware", 2), ("Cook", "Red Pan Cafe", 1)])
        self.assertEqual(p["skipped"], ["Languages"])

    def test_more_layouts(self):
        jobs = lambda text: [(j["title"], j["company"], len(j["points"])) for j in importer.parse("Robin Hale\n\nRelevant Experience\n" + text)["jobs"]]
        self.assertEqual(jobs("Cook\nRed Pan Cafe\nBallarat, VIC\n2017 - 2018\n- Cooked\n"), [("Cook", "Red Pan Cafe", 1)])
        self.assertEqual(jobs("Red Pan Cafe\nCook\nSummer 2017 - 18\n\u2022 Cut food waste by\n30% over one year\n"), [("Cook", "Red Pan Cafe", 1)])
        self.assertEqual(jobs("2019 - 2020\nCook\nRed Pan Cafe\n- Cooked\n2017 - 2018\nDriver\nBlue Van Co\n- Drove\n"), [("Cook", "Red Pan Cafe", 1), ("Driver", "Blue Van Co", 1)])
        self.assertEqual(importer.parse("Warehouse Team Leader\nRobin Hale\n\nSkills\nStock")["contact"]["name"], "Robin Hale")

    def test_company_first_and_bars(self):
        p = importer.parse("Robin Hale\nrobin@example.com\n\nExperience\nAcme Pty Ltd, Melbourne VIC\nWarehouse Manager Feb 2020 - Present\n- Ran the late sort\nOak Foods Pty Ltd\nPicker 2017 - 2020\n- Picked orders\n")
        self.assertEqual([(j["title"], j["company"].split(",")[0]) for j in p["jobs"]], [("Warehouse Manager", "Acme Pty Ltd"), ("Picker", "Oak Foods Pty Ltd")])
        p = importer.parse("Robin Hale\nrobin@example.com\n\nExperience\nWarehouse Manager | Acme | Melbourne | Feb 2020 - Present\n- Ran the late sort\n")
        self.assertEqual((p["jobs"][0]["title"], p["jobs"][0]["company"]), ("Warehouse Manager", "Acme"))

    def test_a_promotion_is_a_new_job(self):
        mine, found = person(), importer.parse(SAMPLE)
        found["jobs"][0]["title"] = "Warehouse Manager"
        self.assertEqual(importer.merge(mine, found), 1)

    def test_linkedin_pdf(self):
        text = """Contact
robin.hale@example.com
www.linkedin.com/in/robin-
hale-example (LinkedIn)
Top Skills
Stock control
Forklift safety
Rostering
Robin Hale
Warehouse Team Leader
Ballarat, Victoria, Australia
Summary
I like a tidy warehouse.
Experience
Harbour Lane Foods
Warehouse Team Leader
March 2022 - Present (4 years)
Ballarat, Victoria, Australia
Lead a crew of 8.
Quick Post Couriers
3 years
Depot Lead
January 2019 - January 2020 (1 year)
Ran the late sort.
Driver
January 2017 - January 2019 (2 years)
Page 1 of 1"""
        p = importer.parse(text)
        self.assertEqual([(j["title"], j["company"], len(j["points"])) for j in p["jobs"]],
                         [("Warehouse Team Leader", "Harbour Lane Foods", 1), ("Depot Lead", "Quick Post Couriers", 1), ("Driver", "Quick Post Couriers", 0)])
        self.assertEqual((p["contact"]["name"], p["skills"]), ("Robin Hale", ["Stock control", "Forklift safety", "Rostering"]))
        again = importer.parse(text.replace("Ran the late sort.", "Ran the late sort"))
        self.assertEqual([j["company"] for j in again["jobs"]], ["Harbour Lane Foods", "Quick Post Couriers", "Quick Post Couriers"])
        self.assertEqual(p["contact"]["linkedin"], "www.linkedin.com/in/robin-hale-example")
        mine = person()
        self.assertEqual(importer.merge(mine, p), 2)
        self.assertEqual(mine["contact"]["name"], "Robin Hale")


class Answering(unittest.TestCase):
    def says(self, label, **more):
        return answers.answer(label, person(**more))["value"]

    def test_contact(self):
        self.assertEqual(self.says("First name *"), "Robin")
        self.assertEqual(self.says("Last Name"), "Hale")
        self.assertIsNone(self.says("Referee's name"))
        self.assertIsNone(self.says("Emergency contact phone"))

    def test_work_rights_need_a_named_country(self):
        self.assertEqual(self.says("Are you legally authorised to work in Australia?"), "Yes")
        self.assertEqual(self.says("Will you require visa sponsorship to work in Australia?"), "No")
        for label in ("Are you legally authorised to work in Canada?", "Are you authorised to work in this country?", "Can you work in Australia without visa sponsorship?",
                      "Are you legally authorised to work for us?", "Do you have a visa for Australia?"):
            self.assertIsNone(self.says(label), label)

    def test_work_rights_lookalikes_stay_blank(self):
        for label in ("Will you now or in the future require sponsorship to work in Australia?", "Do you have the right to work in Australia?", "Are you legally authorized to work in Australia? *"):
            self.assertIsNotNone(self.says(label), label)
        for label in ("Have you ever been refused the right to work in Australia?", "Has your right to work in Australia ever been revoked?", "Do you lack the right to work in Australia?", "Does your right to work in Australia expire?",
                      "Is there anything that would affect your right to work in Australia?", "Does your partner have the right to work in Australia?", "Are you able to work in Australia without needing sponsorship?",
                      "I do not require visa sponsorship to work in Australia", "Have you previously required sponsorship to work in Australia?", "Are you unable to work in Australia?"):
            self.assertIsNone(self.says(label), label)
        p = person()
        p["work_countries"] = ["Ireland"]
        self.assertIsNone(answers.answer("Are you authorised to work in Northern Ireland?", p)["value"])
        self.assertEqual(answers.answer("Are you authorised to work in Ireland?", p)["value"], "Yes")

    def test_private_and_one_off_questions_are_never_saved(self):
        for label in ("Driver licence number", "Medicare number", "NHS number", "PIN", "Mother's maiden name", "Year of birth", "Are you over 18?", "What is your US citizenship status?", "Have you worked for us before?",
                      "Do you know anyone who works here?", "Were you referred by an employee?"):
            self.assertFalse(answers.can_remember(label), label)
        self.assertTrue(answers.can_remember("Preferred shift"))

    def test_pay_only_when_plainly_asked(self):
        p = person()
        p["wants"].update(pay="70000", fill_pay=True)
        for label in ("Do you agree to our expected salary?", "Do you require a salary above the advertised range?"):
            self.assertIsNone(answers.answer(label, p)["value"], label)

    def test_names_with_three_words(self):
        p = person()
        p["contact"]["name"] = "Mary Ann Smith"
        self.assertIsNone(answers.answer("Last name", p)["value"])
        p["contact"]["last"] = "Smith"
        self.assertEqual([answers.answer(x, p)["value"] for x in ("First name", "Last name")], ["Mary Ann", "Smith"])

    def test_never_guesses(self):
        for label in ("How many years of forklift experience do you have?", "Have you ever been convicted of a crime?", "Gender", "Do you have a disability?", "I agree to the terms",
                      "Current salary", "Expected salary", "Are you bound by a non-compete?", "Passport number", "Password", "Date of birth", "Why do you want to work here?", ""):
            self.assertIsNone(self.says(label), label)

    def test_close_but_different_questions_stay_blank(self):
        p = person()
        p["common"] = {"notice": "4 weeks", "driver": "Yes", "travel": "Yes", "relocate": "Yes"}
        p["wants"].update(pay="70000", fill_pay=True)
        for q in ("Do you have a current driver's licence?", "Are you willing to travel for work?", "Are you willing to relocate?", "Expected salary"):
            self.assertIsNotNone(answers.answer(q, p)["value"], q)
        for q in ("Do you have a heavy rigid driver's licence?", "Do you have a driver's licence that is currently suspended?", "Willing to travel overseas up to 75% of the time?",
                  "Willing to relocate to Perth at your own expense?", "Are you an Australian citizen with the right to work in Australia?", "Expected hourly rate", "Expected salary in USD"):
            self.assertIsNone(answers.answer(q, p)["value"], q)

    def test_someone_elses_contact_details_stay_blank(self):
        p = person()
        rows = [{"label": "Email", "section": "Your details"}, {"label": "Email", "section": "Referee"}, {"label": "Phone", "section": "Emergency contact"}, {"label": "Email", "section": ""}]
        self.assertEqual([bool(r["value"]) for r in answers.decide(rows, p)], [True, False, False, False])
        for title in ("Store Manager", "Employment application", "Education Officer", "Customer Experience Lead"):
            self.assertTrue(answers.decide([{"label": "Email", "section": title}], p)[0]["value"], title)

    def test_saved_answers_never_cover_per_job_questions(self):
        saved = [{"question": "Do you need sponsorship?", "answer": "No"}, {"question": "Favourite tool", "answer": "Tape gun"}]
        self.assertIsNone(self.says("Do you need sponsorship?", remembered=saved))
        self.assertEqual(self.says("Favourite tool *", remembered=saved), "Tape gun")
        self.assertFalse(answers.can_remember("Have you ever been convicted?"))

    def test_more_private_questions(self):
        for label in ("Do you identify as transgender?", "Are you a member of the LGBTQ+ community?", "Have you ever pleaded guilty to a felony?", "Do you have any pending charges?", "Have you ever been in prison?",
                      "Do you need any reasonable adjustments?", "Do you need adjustments for the interview?", "Nationality", "Are you neurodivergent?", "Do you have a pre-existing condition?", "Are you a member of a trade union?",
                      "What is your political affiliation?", "Are you 18 years or older?", "Are you 18 or over?"):
            self.assertTrue(answers.private(label), label)
        for label in ("Preferred shift", "Do you have a forklift licence?", "Which store is closest to you?"):
            self.assertFalse(answers.private(label), label)

    def test_answers_that_lean_on_another_question_are_never_saved(self):
        for label in ("Please explain", "If yes, please give details", "If no, why not?", "Details", "Please specify", "Provide further information", "Other"):
            self.assertFalse(answers.can_remember(label), label)
        self.assertIsNone(self.says("Please explain", remembered=[{"question": "Please explain", "answer": "I left"}]))

    def test_what_goes_in_the_saved_copy(self):
        for row in ({"label": "Details", "section": "Criminal history", "kind": "text"}, {"label": "", "kind": "text"}, {"label": "I will work weekends", "kind": "checkbox"}, {"label": "Nationality", "kind": "text"}):
            self.assertFalse(answers.keep(row, "Storeperson"), row)
        self.assertTrue(answers.keep({"label": "Preferred shift", "section": "Your work", "kind": "text"}, "Storeperson"))
        self.assertTrue(answers.keep({"label": "Preferred shift", "section": "Health Services Officer", "kind": "text"}, "Health Services Officer"))

    def test_common_labels(self):
        p = person()
        p["contact"].update(phone="+61 400 000 000", city="Ballarat", state="Victoria", postcode="3350", country="Australia", linkedin="linkedin.com/in/x", website="https://x.example")
        p["common"] = {"notice": "2 weeks", "start": "In two weeks", "heard": "Company website"}
        p["wants"].update(pay="70000", fill_pay=True)
        p["jobs"][0]["dates"] = "Feb 2020 - Present"
        for label, value in (("Location", "Ballarat, Victoria"), ("Current location", "Ballarat, Victoria"), ("City, State", "Ballarat, Victoria"), ("State / Region", "Victoria"), ("Zip/Postal Code", "3350"), ("Country/Region", "Australia"),
                             ("Primary phone", "+61 400 000 000"), ("Mobile number (including country code)", "+61 400 000 000"), ("LinkedIn profile link", "linkedin.com/in/x"), ("Personal website", "https://x.example"),
                             ("Notice period (in weeks)", "2"), ("Desired start date", "In two weeks"), ("Expected salary (AUD)", "70000"), ("How did you hear about Little Creek?", "Company website"),
                             ("Do you have full working rights in Australia?", "Yes"), ("Current company", p["jobs"][0]["company"]), ("Current title", p["jobs"][0]["title"])):
            self.assertEqual(answers.answer(label, p)["value"], value, label)
        for label in ("Post", "Notice period (in days)", "Expected salary (USD)", "Address Line 2", "Middle name", "Preferred name", "Preferred location"):
            self.assertIsNone(answers.answer(label, p)["value"], label)
        p["work_countries"] = ["United States"]
        for label in ("Are you authorized to work in the U.S.?", "Are you legally authorized to work in the U.S. for any employer?", "Are you authorized to work in the US?"):
            self.assertEqual(answers.answer(label, p)["value"], "Yes", label)
        p["jobs"][0]["dates"] = "2019 - 2020"
        self.assertIsNone(answers.answer("Current company", p)["value"])

    def test_options(self):
        self.assertEqual(answers.pick(["Yes", "No"], "Yes"), "Yes")
        self.assertEqual(answers.pick(["USA", "United States Minor Outlying Islands"], "United States"), "USA")
        for options, want in ((["Yes, with visa sponsorship", "No"], "Yes"), (["Yes", "No, but I will in the future"], "No"), (["Victoria (Canada)"], "Victoria")):
            self.assertIsNone(answers.pick(options, want), options)
        self.assertIsNone(answers.pick(["Not sure", "Yes"], "No"))


class Checking(unittest.TestCase):
    def test_figures_match_whole_numbers(self):
        self.assertFalse(check.check_letter("I packed 1200 orders and cut mistakes to 1 percent.", person())["problems"])
        for wrong in ("I led 80 people.", "I packed 200 orders.", "I led 12 people."):
            self.assertTrue(check.check_letter(wrong, person())["problems"], wrong)

    def test_stock_phrases_and_gaps(self):
        found = check.check_letter("I would welcome a chat. I have a proven track record. [why]", person())
        self.assertEqual((len(found["problems"]), len(found["notes"])), (1, 2))

    def test_qualifications_and_number_words(self):
        p = person()
        p["education"] = []
        self.assertTrue(check.check_letter("I have a nursing degree.", p)["problems"])
        self.assertTrue(any("eleven" in n for n in check.check_letter("I did this for eleven years.", p)["notes"]))

    def test_ad(self):
        ad = "Storeperson\n\u2022 Forklift licence required\n\u2022 Stock control experience\nPay a registration fee of $50 by WhatsApp\n"
        found = check.read_ad(ad, person())
        self.assertIn("Could be a scam", [f["name"] for f in found["flags"]])
        self.assertEqual({a["text"]: bool(a["close"]) for a in found["asks"]}["Forklift licence required"], False)
        self.assertTrue({a["text"]: bool(a["close"]) for a in found["asks"]}["Stock control experience"])


class Sites(unittest.TestCase):
    def test_off_limits(self):
        for url in ("https://www.linkedin.com/jobs/1", "https://au.indeed.com/x", "https://au.seek.com/job/1", "https://www.seek.com.au/job/1", "https://my.greenhouse.io/", "https://my.greenhouse.com/", "https://lnkd.in/x"):
            self.assertTrue(form.off_limits(url), url)
        for url in ("https://boards.greenhouse.io/x", "https://careers.example.com/?from=linkedin.com", "https://notlinkedin.com", "https://seekers.example.com"):
            self.assertIsNone(form.off_limits(url), url)

    def test_there_is_no_submit_code(self):
        code = (ROOT / "jobrunner_apply/form.py").read_text(encoding="utf-8").split('"""', 2)[2]
        self.assertNotRegex(code, r"(?i)requestSubmit|\.submit\(|press\(\"Enter|keyboard|mouse")
        self.assertEqual(len(re.findall(r"\.click\(", code)), 2, "only a list and one of its choices are ever clicked")


class Extras(unittest.TestCase):
    def test_button_reads_forms_the_same_way(self):
        sys.path.insert(0, str(ROOT / "tools"))
        import make_extension
        self.assertEqual((ROOT / "extension/fields.js").read_text(encoding="utf-8"), make_extension.made(), "run tools/make_extension.py")
        self.assertNotRegex((ROOT / "extension/popup.js").read_text(encoding="utf-8"), r"requestSubmit|\.submit\(|Enter")

    def test_translations_match_real_sentences(self):
        words = re.sub(r"\\u([0-9a-f]{4})", lambda m: chr(int(m.group(1), 16)), (ROOT / "jobrunner_apply/web/app.js").read_text(encoding="utf-8")).replace("\\'", "'")
        for file in (ROOT / "jobrunner_apply/web/lang").glob("*.json"):
            for english in json.loads(file.read_text(encoding="utf-8")):
                self.assertIn(english, words, file.name)


class Tidying(unittest.TestCase):
    def setUp(self):
        self.p = store.blank()

    def send(self, *names, ago=0):
        for n in names:
            self.p["applications"].insert(0, {"company": n, "role": "Cook", "date": (datetime.date.today() - datetime.timedelta(days=ago)).isoformat()})

    def due(self, when, waited=0, **more):
        self.p["tidy"].update(when=when, since=int(time.time()) - waited, **more)
        return store.tidy(self.p)["due"]

    def test_when(self):
        for when in (*store.TIDY, "custom"):
            self.assertFalse(self.due(when, 10**8), "nothing sent, nothing to do")
        self.send("Corella")
        self.assertTrue(self.due("each"))
        self.assertFalse(self.due("three", 10**8))
        for when, wait in (("hour", 3600), ("day", 86400), ("week", 604800)):
            self.assertFalse(self.due(when, wait - 60), when)
            self.assertTrue(self.due(when, wait), when)
        self.assertFalse(self.due("off", 10**8))
        self.assertFalse(self.due("custom", 10**8, number=2, unit="jobs"))
        self.assertTrue(self.due("custom", 7200, number=2, unit="hours"))
        self.assertFalse(self.due("custom", 86400, number=2, unit="days"))
        self.send("Galah", "Magpie")
        self.assertTrue(self.due("three"))
        self.assertTrue(self.due("custom", 0, number=2, unit="jobs"))

    def test_search_and_done(self):
        self.send('Corella "Hardware" {in:sent}', ago=3)
        self.send("Smith & Sons", "Smith & Sons", "")
        found = store.tidy(self.p)
        self.assertEqual(found["search"], 'in:inbox newer_than:5d {"Smith & Sons" "Corella Hardware in sent"} {application applying applied candidate}')
        self.assertTrue(found["gmail"].startswith("https://mail.google.com/mail/#search/in%3Ainbox"))
        store.tidied(self.p, 3)   # the newest was sent while the person was tidying
        self.assertEqual([a.get("tidied", False) for a in self.p["applications"]], [False, True, True, True])

    def test_a_job_with_no_company(self):
        self.send("")
        self.assertEqual(store.tidy(self.p)["gmail"], "")

    def test_old_backups_still_load(self):
        old = store.blank()
        del old["tidy"]
        old["applications"] = [{"company": "Corella", "role": "Cook", "date": "2026-12-01"}]
        self.assertEqual(len(store.tidy(store.from_backup(old))["waiting"]), 1)


class FindingJobs(unittest.TestCase):
    def test_links(self):
        for link, want in (("https://boards.greenhouse.io/acme", ("greenhouse", "acme")), ("https://job-boards.greenhouse.io/acme/jobs/12", ("greenhouse", "acme")),
                           ("https://boards.greenhouse.io/embed/job_app?for=acme&token=12", ("greenhouse", "acme")), ("jobs.ashbyhq.com/acme/1", ("ashby", "acme")),
                           ("https://jobs.lever.co/acme", ("lever", "acme")), ("https://www.linkedin.com/jobs/1", None), ("https://example.com/?x=jobs.lever.co/acme", None)):
            self.assertEqual(find_jobs.board(link), want, link)

    def test_whole_words(self):
        self.assertTrue(find_jobs.fits("AI Engineer", ["ai"]))
        self.assertFalse(find_jobs.fits("Maintenance Engineer", ["ai"]))
        self.assertTrue(find_jobs.fits("Anything", []))

    def test_each_board(self):
        self.assertEqual(find_jobs.jobs("greenhouse", {"jobs": [{"title": "Baker", "location": None, "absolute_url": "u", "updated_at": "2026-12-01T00:00"}]}), [("Baker", "", "u", "2026-12-01")])
        self.assertEqual(find_jobs.jobs("ashby", {"jobs": [{"title": "Baker", "location": "Leeds", "secondaryLocations": [{"location": "York"}], "jobUrl": "u"}]}), [("Baker", "Leeds, York", "u", "")])
        self.assertEqual(find_jobs.jobs("lever", [{"text": "Baker", "categories": {"location": "Leeds"}, "hostedUrl": "u"}]), [("Baker", "Leeds", "u", "")])


class WholeThing(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app, cls.server = server.start(0, headless=True)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()

    def post(self, what, data=None, token=None, host=None):
        r = urllib.request.Request("http://127.0.0.1:%d/do/%s" % (self.app.port, what), json.dumps(data or {}).encode(), {"X-Token": self.app.token if token is None else token})
        if host:
            r.add_header("Host", host)
        return json.load(urllib.request.urlopen(r))

    def assistant(self):
        """Talk to the app the way an AI assistant does, through assistant.py."""
        (store.folder() / "running.json").write_text(json.dumps({"port": self.app.port}))

        def call(name, **data):
            lines = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}, {"jsonrpc": "2.0", "method": "notifications/initialized"},
                     {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": name, "arguments": data}}]
            done = subprocess.run([sys.executable, str(ROOT / "assistant.py")], input="\n".join(map(json.dumps, lines)), capture_output=True, text=True, timeout=60)
            result = json.loads(done.stdout.strip().split("\n")[1])["result"]
            return result["content"][0]["text"], result["isError"]
        self.assertTrue(call("look_at_application")[1], "off until the person turns it on")
        self.post("save", {"helper": True})
        self.post("read_ad", {"ad": "Storeperson wanted for a busy hardware store in Ballarat", "company": "Corella", "role": "Storeperson"})
        self.app.open = [{"question": "Favourite tool", "choices": []}]
        seen, wrong = call("look_at_application")
        self.assertFalse(wrong)
        self.assertIn("Corella", seen)
        for private in ("robin.hale@example.com", "0491", "Robin"):
            self.assertNotIn(private, seen)
        self.assertTrue(call("suggest_letter", text="I led 900 people.")[1])
        self.assertFalse(call("suggest_letter", text="I lead a crew of 8.")[1])
        self.assertTrue(call("suggest_answer", question="Do you have a disability?", answer="No", because="")[1])
        self.assertFalse(call("suggest_answer", question="Favourite tool", answer="Scanner", because="your skills")[1])
        self.assertTrue(call("suggest_answer", question="Favourite tool", answer="Call 0491 570 006", because="")[1], "it can't test a guess at the phone number")
        self.assertIn("rules against", call("open_form", url="https://www.linkedin.com/jobs/1")[0])
        self.assertFalse(call("open_form", url="https://jobs.example.com/1")[1])
        self.assertEqual(self.post("agent_offers")["offers"]["open"], "https://jobs.example.com/1")
        self.assertNotIn("jobs.example.com", str(self.app.sites), "only the person can open a form")
        self.assertIn("Missing: text", call("suggest_letter")[0])
        listed = json.loads(call("emails_to_tidy")[0])
        self.assertTrue(listed["due"] and "Never delete" in listed["rules"])
        self.assertTrue(call("emails_tidied", count=99)[1])
        self.assertFalse(call("emails_tidied", count=len(listed["jobs"]))[1])
        self.assertEqual(json.loads(call("emails_to_tidy")[0])["jobs"], [])
        for name in ("save", "submit", "answer", "record"):
            with self.assertRaises(urllib.error.HTTPError):
                r = urllib.request.Request("http://127.0.0.1:%d/do/agent" % self.app.port, json.dumps({"tool": name}).encode(), {"X-Key": store.key()})
                urllib.request.urlopen(r)
        self.assertEqual(self.post("agent_offers")["offers"]["answers"]["favourite tool"]["answer"], "Scanner")

    def test_only_the_link_opens_the_app(self):
        base = "http://127.0.0.1:%d/" % self.app.port
        with self.assertRaises(urllib.error.HTTPError) as e:
            urllib.request.urlopen(base)
        self.assertEqual(e.exception.code, 403)
        self.assertNotIn(self.app.token.encode(), e.exception.read())
        link = self.app.link()
        browser = urllib.request.build_opener(urllib.request.HTTPCookieProcessor())
        self.assertIn(self.app.token.encode(), browser.open(link).read())
        self.assertIn(self.app.token.encode(), browser.open(base).read())
        with self.assertRaises(urllib.error.HTTPError):
            urllib.request.urlopen(link)   # it works once

    def test_damaged_backups_change_nothing(self):
        before = json.dumps(store.load())
        for change in ({"jobs": ["x"]}, {"jobs": [{"points": None}]}, {"jobs": [{"points": [{"text": 5}]}]}, {"applications": [{}]}, {"contact": {"name": 5}}, {"skills": [None]}, {"version": 2}):
            raw = base64.b64encode(json.dumps({**store.blank(), **change}).encode()).decode()
            with self.assertRaises(urllib.error.HTTPError) as e:
                self.post("restore", {"file": raw})
            self.assertEqual(e.exception.code, 400, change)
        self.assertEqual(json.dumps(store.load()), before)
        self.post("restore", {"file": base64.b64encode(before.encode()).decode()})

    def test_awkward_forms(self):
        """Small pages that have caught us out. The page is served by this test, and it records anything sent to it."""
        sent = []
        html = ["""<h1>Store Manager</h1><form action="/sent"><label for=c>Country</label><button id=c aria-haspopup=listbox>Select</button>
          <fieldset><legend>Are you legally authorised to work in Australia?</legend><label><input type=radio name=a>Yes</label><label><input type=radio name=a>No</label>
          <p>Have you ever been convicted of a crime?</p><label><input type=radio name=b>Yes</label><label><input type=radio name=b>No</label></fieldset>
          <label for=v>Will you require visa sponsorship to work in Australia?</label><select id=v><option value="">Pick</option><option>Yes</option><option>No, but I will in the future</option></select>
          <div style="position:absolute;left:-5000px"><label>Phone <input id=trap></label></div><label style="opacity:0">Email <input id=trap2></label>
          <label id=q for=s>Preferred shift</label><input id=s><label for=t>Favourite tool</label><input id=t></form>"""]

        class Page(http.server.BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass

            def do_GET(self):
                sent.append(self.path)
                self.send_response(200)
                self.send_header("Content-Type", "text/html")
                self.end_headers()
                self.wfile.write(html[0].encode())
        web = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Page)
        threading.Thread(target=web.serve_forever, daemon=True).start()
        self.addCleanup(web.shutdown)
        p = person()
        p["contact"]["country"] = "Australia"
        store.save(p)
        self.post("open_form", {"url": "http://127.0.0.1:%d/" % web.server_port})
        rows = {r["label"]: r for r in self.post("fill")["rows"]}
        run = lambda js: self.app.window.do(lambda: self.app.window.page.evaluate(js))
        self.assertEqual([x for x in sent if "sent" in x], [], "nothing was sent")
        self.assertEqual(run("[...document.querySelectorAll('[name=a],[name=b]')].map(e => e.checked)"), [True, False, False, False])
        self.assertEqual(rows["Have you ever been convicted of a crime?"]["state"], "yours")
        self.assertEqual(run("['v','trap','trap2'].map(i => document.getElementById(i).value)"), ["", "", ""])
        shift = rows["Preferred shift"]
        run("document.getElementById('q').textContent = 'Have you ever been convicted of a crime?'")
        with self.assertRaises(urllib.error.HTTPError):
            self.post("answer", {"key": shift["key"], "label": shift["label"], "value": "No"})
        run("document.forms[0].insertAdjacentHTML('afterbegin', '<label>New one <input></label>')")
        self.post("answer", {"key": rows["Favourite tool"]["key"], "label": "Favourite tool", "value": "Tape gun"})
        self.assertEqual(run("['s','t'].map(i => document.getElementById(i).value)"), ["", "Tape gun"])
        self.app.sites.clear()
        with self.assertRaises(form.Problem):
            self.app.fill({}, only=self.app.sites)   # an assistant can't fill a site the person hasn't used

    def test_custom_time_is_checked(self):
        for number, unit in (("0", "days"), ("2.5", "days"), ("101", "jobs"), ("\u0663", "jobs"), ("2", "years"), ("", "hours")):
            with self.assertRaises(urllib.error.HTTPError):
                self.post("tidy", {"when": "custom", "number": number, "unit": unit})
        out = self.post("tidy", {"when": "custom", "number": "4", "unit": "hours"})
        self.assertEqual(out["tidy"]["how_often"], {"when": "custom", "number": 4, "unit": "hours"})
        self.assertNotIn("profile", self.post("tidy"), "the check that runs every minute must not replace what's being typed")

    def test_other_websites_are_refused(self):
        for bad in ({"token": "wrong"}, {"host": "evil.example"}):
            with self.assertRaises(urllib.error.HTTPError) as e:
                self.post("get", **bad)
            self.assertEqual(e.exception.code, 403)

    def test_practice_form_from_start_to_finish(self):
        self.post("import_resume", {"name": "r.txt", "file": base64.b64encode(SAMPLE.encode()).decode()})
        with self.assertRaises(urllib.error.HTTPError):
            self.post("fill")   # nothing is filled until the person has checked their details
        p = person()
        p["contact"]["country"] = "Australia"
        self.post("save", {k: p[k] for k in ("contact", "jobs", "common", "work_countries", "confirmed")})
        resume = self.post("resume")["files"][0]
        self.assertTrue((store.files() / resume).read_bytes().startswith(b"%PDF"))
        self.post("open_form", {"url": "", "practice": True})
        found = self.post("fill", {"resume": resume})
        rows = {r["label"]: r for r in found["rows"]}
        get = lambda words: next(r for label, r in rows.items() if words in label)
        for words, value in (("First name", "Robin"), ("Last name", "Hale"), ("Email", "robin.hale@example.com"), ("Country", "Australia"), ("authorised", "Yes"), ("visa", "No"), ("notice", "2 weeks"), ("driver", "Yes")):
            self.assertEqual((get(words)["state"], get(words)["value"]), ("filled", value), words)
        self.assertEqual(get("Resume")["state"], "filled")
        self.assertEqual(get("forklift")["state"], "blank")
        self.assertEqual((get("Gender")["state"], get("I declare")["state"]), ("yours", "yours"))
        with self.assertRaises(urllib.error.HTTPError):
            self.post("answer", {"key": get("Gender")["key"], "label": get("Gender")["label"], "value": "Woman"})
        self.post("answer", {"key": get("forklift")["key"], "label": get("forklift")["label"], "value": "0"})
        now = {r["label"]: r["value"] for r in self.post("read_form")["rows"]}
        self.assertEqual(next(v for k, v in now.items() if "forklift" in k), "0")
        self.assertEqual(next(v for k, v in now.items() if "authorised" in k), "Yes")
        self.assertEqual(next(v for k, v in now.items() if "visa" in k), "No")
        self.assertEqual(next(v for k, v in now.items() if "I declare" in k), "")
        self.assertIsNone(self.app.window.do(lambda: self.app.window.page.evaluate("document.body.dataset.submitted || null")), "the form was never sent")
        private = [{"label": "Gender", "value": "Woman", "kind": "select"}, {"label": "Tax file number", "value": "123", "kind": "text"}, {"label": "Have you been convicted of a crime?", "value": "No", "kind": "radio"}]
        self.post("record", {"company": "Little Creek", "role": "Storeperson", "url": "https://x.example/1", "rows": self.post("read_form")["rows"] + private})
        kept = json.dumps(store.load()["applications"])
        for word in ("Gender", "Woman", "Tax file", "convicted"):
            self.assertNotIn(word, kept)
        self.assertIn("forklift", kept)
        self.assertEqual(self.post("applied_before", {"company": "little creek", "role": "Store person"})["before"]["status"], "Sent")
        self.post("tidy", {"when": "each"})
        self.assistant()
        self.app.window.do(lambda: self.app.window.page.reload())
        with self.assertRaises(urllib.error.HTTPError):
            self.post("button", {"url": "https://x.example", "rows": []}, token="wrong")
        r = urllib.request.Request("http://127.0.0.1:%d/do/button" % self.app.port, json.dumps({"url": "https://jobs.example.com/1", "rows": [
            {"label": "Email", "kind": "text", "value": "", "options": []}, {"label": "Gender", "kind": "select", "value": "", "options": ["Woman"]}]}).encode(), {"X-Key": store.key()})
        self.assertEqual([x["state"] for x in json.load(urllib.request.urlopen(r))["rows"]], ["filled", "yours"])
        with self.assertRaises(urllib.error.HTTPError):
            self.post("get", token=store.key())   # the button's code opens nothing else
        self.post("record", {"company": "=1+1", "role": "Trap", "url": "", "rows": []})
        sheet = base64.b64decode(self.post("file", {"name": self.post("spreadsheet")["files"][0]})["file"]).decode("utf-8-sig")
        self.assertIn("'=1+1", sheet)
        saved = self.post("backup")["files"][0]
        self.post("restore", {"file": self.post("file", {"name": saved})["file"]})
        with self.assertRaises(urllib.error.HTTPError):
            self.post("delete_everything", {"sure": "delete"})   # the form window is still open
        self.app.window.do(lambda: [x.close() for x in list(self.app.window.context.pages)])
        self.post("delete_everything", {"sure": "delete"})
        self.assertFalse((store.folder() / "profile.json").exists())


if __name__ == "__main__":
    unittest.main()
