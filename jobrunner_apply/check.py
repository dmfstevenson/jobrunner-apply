"""Read a job ad next to the person's details, and check a letter before it goes anywhere."""
import re

from .store import facts, shareable

FIGURE = re.compile(r"(?<![\w.])(?:[$\u00a3\u20ac]\s?)?\d[\d,]*(?:\.\d+)?\s?(?:%|percent\b|k\b|m\b)?", re.I)
COMMON = set("""a an and any are as at be been being both but by can could do does for from had has have he her his how i if in
into is it its may more most must need needs of on one or other our out over own she should so some such than that the their them
then there these they this those to under up us was we were what when where which who will with within would you your ability able
across all also applicant based candidate candidates demonstrated desirable ensure equivalent essential etc excellent experience
experienced familiar good great have high highly ideal including job knowledge least level like looking minimum people person
plus position preferred previous prior proven relevant required requirement requirements responsibilities role similar skill
skills solid strong successful team teams understanding use using various well willing work working year years new day days time
full part company business environment support help manage management provide make take following""".split())
FLAGS = [
    ("Visa", "The ad says something about visas or the right to work.", r"sponsor|\bvisa\b|right to work|work rights|authori[sz]ed to work|citizen|permanent resident"),
    ("Degree", "The ad mentions a degree.", r"\bdegree\b|bachelor|master'?s\b|\bph\.?d\b"),
    ("Clearance", "The ad mentions a clearance or background check.", r"clearance|police check|background check|working with children"),
    ("Place", "The ad says where you need to be.", r"\bon-?site\b|\bhybrid\b|days? (?:a|per) week in|in (?:the|our) office|\brelocat"),
    ("Hours", "The ad mentions shifts, nights, weekends or being on call.", r"\bshifts?\b|night|weekend|on[- ]call|overtime|rotat"),
    ("Licence", "The ad asks for a licence, ticket or certificate.", r"licen[cs]e|\bticket\b|certifi"),
    ("Could be a scam", "This can be a sign of a scam. Look the company up before you share anything.",
     r"(?<!we )(?<!we'll )(?<!we will )\b(?:pay|send|transfer|deposit)\b[^.]{0,40}\b(?:fee|starter kit)\b|\b(?:whatsapp|telegram|signal app)\b|gift cards?|\b(?:bitcoin|crypto wallet)\b|bank (?:details|account)[^.]{0,40}(?:before|apply|application)|no interview"),
    ("Pay", "The ad mentions pay.", r"[$\u00a3\u20ac]\s?\d|salary|per hour|hourly rate"),
]
STOCK = [
    (r"\bI(?: would|'d) welcome\b", "sounds like a form letter"), (r"\u2014", "long dashes read as stiff; use a comma or a full stop"),
    (r"\bnot (?:just|only|merely)\b[^.]{0,80}\bbut\b", "say the one thing you mean"),
    (r"\b(?:passionate|thrilled|delighted|excited) (?:about|to)\b", "say why you want the job instead"),
    (r"\b(?:delve|tapestry|testament to|ever-evolving|fast-paced|game-chang\w*|cutting-edge|seamless\w*|synerg\w*|spearhead\w*|leverag\w*|supercharg\w*|unlock\w*|robust|holistic\w*)\b", "a word people rarely say out loud"),
    (r"\bproven track record\b|\bhit the ground running\b|\bunique opportunity\b|\bperfect fit\b|\bdynamic team\b", "a stock phrase"),
    (r"\bIn today's\b", "a stock opening"),
]
ASKS = re.compile(r"experience|require|must|abilit|knowledge|licen[cs]e|certif|degree|qualificat|skill|proficien|familiar|understanding|able to|\bticket\b", re.I)
BULLET = re.compile(r"^\s*(?:[\u2022\u25cf\u25aa\u00b7*]|[-\u2013]\s|\d+[.)]\s)\s*")


def root(word):
    word = word.lower().strip(".'")
    for end, new in (("ies", "y"), ("ing", ""), ("ed", ""), ("es", ""), ("s", "")):
        if word.endswith(end) and len(word) - len(end) >= 4:
            return word[:-len(end)] + new
    return word


def words(text):
    found = re.findall(r"[A-Za-z][A-Za-z+#.'-]*", text)
    return {root(w) for w in found if w.lower().strip(".'") not in COMMON and len(w) > 1}


def read_ad(text, profile):
    lines = [re.sub(r"\s+", " ", x).strip() for x in text.split("\n") if x.strip()]
    flags = []
    for name, note, pattern in FLAGS:
        hits = [x for x in lines if re.search(pattern, x, re.I)]
        if hits:
            flags.append({"name": name, "note": note, "quotes": [h[:260] for h in hits[:3]]})
    avoid = [w.strip() for w in profile["wants"]["avoid"].split(",") if w.strip()]
    hits = [x for x in lines if any(re.search(r"\b%s\b" % re.escape(w), x, re.I) for w in avoid)]
    if hits:
        flags.insert(0, {"name": "On your avoid list", "note": "You asked us to point this out.", "quotes": [h[:260] for h in hits[:3]]})
    known = [(f, words(f["text"])) for f in facts(profile)]
    asks = []
    for line in lines:
        plain = BULLET.sub("", line)
        if not 12 <= len(plain) <= 320 or not (BULLET.match(line) or ASKS.search(plain)):
            continue
        if re.search(FLAGS[0][2], plain, re.I):
            continue   # visa lines are shown above, not matched against work history
        need = words(plain)
        scored = sorted(((len(need & have), i) for i, (_, have) in enumerate(known)), key=lambda s: (-s[0], s[1]))
        close = [known[i][0] for score, i in scored[:2] if score]
        asks.append({"text": plain, "close": close})
        if len(asks) == 25:
            break
    return {"flags": flags, "asks": asks}


def figures(text):
    """Every number, written one way, so 1,200 and 1200 match but 40 never matches 400."""
    out = {}
    for m in FIGURE.finditer(text):
        shown = m.group(0).strip()
        plain = re.sub(r"[\s,$\u00a3\u20ac]", "", shown.lower()).replace("percent", "%")
        out[plain] = shown
    return out


def check_letter(text, profile, ad="", private=True):
    """private=False is for an assistant: it must not be able to test guesses about the person's contact details or saved answers."""
    problems, notes = [], []
    known = "\n".join(f["text"] for f in (facts(profile) if private else shareable(profile)))
    if private:
        known += "\n" + " ".join(map(str, [*profile["contact"].values(), *profile["common"].values()]))
    have, in_ad = figures(known), figures(ad)
    for plain, shown in figures(text).items():
        if plain in have:
            continue
        if plain in in_ad:
            notes.append("\u201c%s\u201d is in the job ad but not in your details. Fine if you're talking about their job, not yours." % shown)
        else:
            problems.append("\u201c%s\u201d isn't in your details. Add it there if it's true, or take it out." % shown)
    for m in re.finditer(r"\b(?:degree|bachelor\w*|master'?s|diploma|certificate|certified|licen[cs]ed?|qualified|apprentice\w*)\b", text, re.I):
        if not re.search(r"\b%s" % re.escape(m.group(0)[:6]), known, re.I):
            problems.append("\u201c%s\u201d: we couldn't find that qualification in your details. Add it there if you have it, or take it out." % m.group(0))
    spelled = sorted({m.group(0).lower() for m in re.finditer(r"\b(?:two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|fifteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundreds?|thousands?|millions?|dozens?)\b", text, re.I)} - set(re.findall(r"[a-z]+", known.lower())))
    if spelled:
        notes.append("We can't check numbers written as words. Make sure these are right: %s." % ", ".join(spelled))
    for m in re.finditer(r"\[[^\]\n]{0,60}\]", text):
        problems.append("There's still a gap to fill in: %s" % m.group(0))
    for pattern, why in STOCK:
        for m in re.finditer(pattern, text, re.I):
            notes.append("\u201c%s\u201d: %s." % (m.group(0), why))
    mine, theirs = words(known), set()
    for ask in read_ad(ad, profile)["asks"] if ad else []:
        if not ask["close"]:
            theirs |= words(ask["text"])
    for word in sorted((words(text) & theirs) - mine):
        notes.append("You mention \u201c%s\u201d. The ad asks for it, but we couldn't find it in your details." % word)
    if len(text.split()) > 400:
        notes.append("This is %d words. Most people keep a letter under a page, about 350." % len(text.split()))
    return {"problems": problems, "notes": notes}


def draft_letter(profile, role, company, person, why, picks):
    contact = profile["contact"]
    parts = ["Hello %s," % person if person else "Hello,",
             "I'm applying for the %s job%s. %s" % (role or "[job title]", " at " + company if company else "", why.strip() or "[Say in your own words why you want this job.]")]
    chosen = [f for f in facts(profile) if f["text"] in picks]
    if chosen:
        parts.append("Some of my work that fits what you've asked for:\n" + "\n".join("\u2022 " + f["text"].rstrip(".") + ("" if f["from"].startswith("your ") else " (%s)" % f["from"]) for f in chosen))
    notice = profile["common"].get("notice", "")
    if notice:
        parts.append("My notice period: %s." % notice.rstrip("."))
    parts += ["Thanks for reading. I'd be glad to talk it through.", contact["name"]]
    return "\n\n".join(parts)
