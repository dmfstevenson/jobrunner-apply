"""Look for jobs on companies' own job boards. Nothing about you is sent, and it doesn't sign in to anything.

    python find_jobs.py --job "designer, ux" --place "canada, toronto"
    python find_jobs.py --job "nurse" --place "leeds" https://jobs.lever.co/acompany

Add links to the job boards of companies you like. With no links it looks at a starter list of about 60, mostly tech companies.
It reads the public job lists that Greenhouse, Ashby and Lever give out for this:
developers.greenhouse.io/job-board.html, developers.ashbyhq.com/docs/public-job-posting-api, github.com/lever/postings-api
"""
import argparse
import concurrent.futures
import json
import re
import sys
import urllib.error
import urllib.request

STARTERS = {
    "greenhouse": "airbnb airtable asana block brex buzzfeed calendly carta checkr chime coinbase datadog discord doordashusa dropbox duolingo faire flexport gusto hellofresh instacart khanacademy lucidmotors lyft natera newrelic oscar peloton pinterest reddit robinhood roblox samsara scopely squarespace toast twitch waymo wikimedia".split(),
    "ashby": "benchling deliveroo duck-duck-go hims-and-hers lemonade linear multiverse notion patreon posthog quora ramp replit sentry vanta zapier".split(),
    "lever": "crypto lyrahealth matchgroup outreach ro veeva wealthfront".split(),
}
WHERE = {
    "greenhouse": "https://boards-api.greenhouse.io/v1/boards/%s/jobs",
    "ashby": "https://api.ashbyhq.com/posting-api/job-board/%s",
    "lever": "https://api.lever.co/v0/postings/%s?mode=json",
}
LINKS = [
    (r"(?:job-)?boards\.greenhouse\.io/(?:embed/job_(?:app|board)\?(?:.*&)?for=)?([\w.-]+)", "greenhouse"),
    (r"jobs\.ashbyhq\.com/([\w.%-]+)", "ashby"),
    (r"jobs\.lever\.co/([\w.-]+)", "lever"),
]


def board(link):
    """Turn a pasted link into (kind, company), or None if it isn't a board we can read."""
    for pattern, kind in LINKS:
        found = re.match(r"(?:https?://)?" + pattern, link.strip())
        if found:
            return kind, found[1]
    return None


def jobs(kind, data):
    """The same four things from each kind of board: title, place, link, date."""
    if kind == "greenhouse":
        return [(j["title"], (j.get("location") or {}).get("name") or "", j["absolute_url"], (j.get("updated_at") or "")[:10]) for j in data.get("jobs", [])]
    if kind == "ashby":
        return [(j["title"], ", ".join([j.get("location") or ""] + [p.get("location") or "" for p in j.get("secondaryLocations") or []]), j["jobUrl"], (j.get("publishedAt") or "")[:10]) for j in data.get("jobs", [])]
    return [(j["text"], (j.get("categories") or {}).get("location") or "", j["hostedUrl"], "") for j in data]


def words(text):
    return [w.strip().lower() for w in text.split(",") if w.strip()]


def fits(text, wanted):
    """True if any of the wanted words is in the text as a whole word. "ai" doesn't match "maintenance"."""
    return not wanted or any(re.search(r"(?<!\w)" + re.escape(w) + r"(?!\w)", text.lower()) for w in wanted)


def read(item):
    kind, company = item
    try:
        with urllib.request.urlopen(urllib.request.Request(WHERE[kind] % company, headers={"User-Agent": "jobrunner-apply"}), timeout=15) as answer:
            return item, jobs(kind, json.load(answer))
    except (urllib.error.URLError, OSError, ValueError, KeyError, TypeError, AttributeError):
        return item, None


def main(args=None):
    ask = argparse.ArgumentParser(description="Look for jobs on companies' own job boards.")
    ask.add_argument("--job", default="", help='words from the job title, like "designer, ux"')
    ask.add_argument("--place", default="", help='places, like "canada, toronto"')
    ask.add_argument("boards", nargs="*", help="links to companies' Greenhouse, Ashby or Lever job boards")
    got = ask.parse_args(args)
    if not got.job and not got.place:
        ask.error("say what you're looking for with --job, --place or both")
    look = []
    for link in got.boards:
        if board(link):
            look.append(board(link))
        else:
            print("Can't read this one, so it was skipped:", link)
    if not got.boards:
        look = [(kind, name) for kind, names in STARTERS.items() for name in names]
    count, missing = 0, []
    with concurrent.futures.ThreadPoolExecutor(8) as pool:
        for (kind, company), found in pool.map(read, look):
            if found is None:
                missing.append(company)
                continue
            for title, place, link, date in found:
                if fits(title, words(got.job)) and fits(place, words(got.place)):
                    count += 1
                    print("\n%s: %s\n  %s\n  %s" % (company, title, "  ".join(x for x in (place, date) if x), link))
    print("\nJobs found: %d. Companies that answered: %d." % (count, len(look) - len(missing)))
    if missing:
        print("No answer from:", ", ".join(missing))
    print("Read the ad before you apply. A job marked remote may still want you in an office.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
