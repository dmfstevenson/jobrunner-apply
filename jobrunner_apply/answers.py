"""Decide what goes in a form field. The rule for everything here: if we aren't sure, leave it blank and say so."""
import re

# Always left to the person, and never saved. A guess here could be a false statement in someone's name.
YOURS = [
    (r"password|passcode|verification code|one[- ]time code", "Type passwords and codes in the form yourself."),
    (r"passport (?:no|num)|social security|\bssn\b|tax file|\btfn\b|national (?:id|insurance)|bank (?:account|details)|\biban\b|card number", "Private ID and bank numbers are never kept here."),
    (r"\bi (?:have read|agree|accept|acknowledge|certify|confirm|declare|consent|understand|authori[sz]e)\b|by (?:ticking|checking|submitting|signing)|terms (?:and|&|of)|privacy|declaration|\bsignature\b|e-?sign", "This is a promise in your name. Read it, then answer it in the form."),
    (r"convict|criminal|offen[cs]e|\barrest|disciplin|dismissed|terminated|misconduct|bankrupt|litigation|investigat", "Only you can answer this one."),
    (r"non-?compete|non-?solicit|restrictive covenant|confidentiality agreement|bound by", "This is about agreements you've signed. Only you can answer it."),
    (r"disab|medical|health|injur|vaccin|\bpregnan", "It's up to you whether to answer questions about your health."),
    (r"\bgender|\bsex\b|\brace\b|ethnic|veteran|sexual|religio|pronoun|\bage\b|date of birth|birth ?date|aboriginal|indigenous|hispanic|marital", "It's up to you whether to answer this one."),
    (r"conflict of interest|related to (?:any|an|someone)|relatives?\b|family member", "Only you know this one."),
]
PER_JOB = re.compile(r"sponsor|\bvisa\b|authori[sz]|right to work|work rights|eligible to work|legally|salary|compensation|\bpay\b|remuneration|how many years|years of|why (?:do|are|would)|cover letter", re.I)
CONTACT = [
    ("first", r"(?:legal |preferred )?(?:first|given) names?"), ("last", r"(?:legal )?(?:last|family) name|surname"),
    ("name", r"(?:your )?(?:full |legal )*name|name \(?first and last\)?"), ("email", r"(?:your )?e-?mail(?: address)?|(?:confirm|re-?enter) (?:your )?e-?mail(?: address)?"),
    ("phone", r"(?:your )?(?:mobile|cell|phone|telephone|contact)(?: phone)?(?: number)?"),
    ("address", r"(?:street |home |postal )?address(?: line 1)?"), ("city", r"(?:current )?(?:city|town|suburb)(?: / ?town)?"),
    ("state", r"state(?: ?(?:/|or) ?(?:province|territory))?|province"), ("postcode", r"(?:post|postal|zip)[ -]?(?:code)?"),
    ("country", r"country(?: of residence)?"), ("linkedin", r"linkedin(?: profile)?(?: url)?"),
    ("website", r"(?:personal |your )?(?:website|portfolio)(?: url)?|website(?: ?/ ?portfolio)?"),
]
COMMON = [
    {"id": "notice", "ask": "How much notice do you have to give?", "eg": "2 weeks", "match": r"notice period|how much notice|current notice"},
    {"id": "start", "ask": "When could you start?", "eg": "Two weeks after an offer", "match": r"when (?:can|could|would) you (?:be able to )?start|earliest (?:possible )?start|available to start|availability to start"},
    {"id": "relocate", "ask": "Would you move for a job?", "choices": ["Yes", "No"], "match": r"willing to relocat|open to relocat|able to relocat|consider relocat"},
    {"id": "driver", "ask": "Do you have a current driver's licence?", "choices": ["Yes", "No"], "match": r"(?:have|hold)[^?]{0,30}driv\w*'?s? licen[cs]e"},
    {"id": "travel", "ask": "Are you happy to travel for work?", "choices": ["Yes", "No"], "match": r"(?:willing|able|happy) to travel"},
    {"id": "heard", "ask": "How do you usually find jobs?", "eg": "Company website", "match": r"how did you (?:hear|find|learn)|where did you (?:hear|find|see)"},
]
COUNTRIES = {
    "Australia": r"australia", "New Zealand": r"new zealand", "United States": r"united states|\bu\.?s\.?a?\b(?!\w)", "Canada": r"canada",
    "United Kingdom": r"united kingdom|\bu\.?k\.?\b|britain", "Ireland": r"ireland", "Singapore": r"singapore", "India": r"\bindia\b",
    "Germany": r"germany", "France": r"france", "Netherlands": r"netherlands", "South Africa": r"south africa", "Philippines": r"philippines", "Malaysia": r"malaysia",
}


def norm(text):
    return re.sub(r"[\s*:?\u2009]+", " ", re.sub(r"\((?:required|optional)\)|\b(?:required|optional)$", "", text or "", flags=re.I)).strip().lower()


def countries_in(text):
    # "us" as a word usually means the employer ("tell us"), so the short form counts only in capitals.
    found = []
    for name, pattern in COUNTRIES.items():
        if name == "United States":
            if re.search(r"united states", text, re.I) or re.search(r"\bU\.?S\.?A?\b", text):
                found.append(name)
        elif re.search(pattern, text, re.I):
            found.append(name)
    return found


def leave(why, yours=False):
    return {"value": None, "why": why, "yours": yours}


def give(value, source):
    return {"value": value, "why": source, "yours": False}


def work_rights(label, profile):
    can = re.search(r"authori[sz]ed|right to work|work rights|eligible to work|legally (?:able|entitled|permitted|allowed)|permitted to work", label, re.I)
    visa = re.search(r"sponsor|\bvisa\b", label, re.I)
    if not can and not visa:
        return None
    if can and visa:
        return leave("This asks two things at once, about visas and the right to work. Read it closely and pick the answer yourself.")
    named = countries_in(label)
    if len(named) != 1:
        return leave("This is about the right to work, but it doesn't name one country we recognise. Please answer it yourself.")
    if named[0] not in profile["work_countries"]:
        return leave("You haven't told us you can work in %s, so we left this blank." % named[0])
    if can and re.search(r"\bnot\b|\bunable\b", label, re.I) or visa and not re.search(r"\b(?:need|require)", label, re.I):
        return leave("The wording here is unusual. Please answer it yourself.")
    return give("Yes" if can else "No", "You said you can work in %s without a visa" % named[0])


def answer(label, profile):
    """What to put in a field with this label. The value is None when the person needs to answer."""
    plain = norm(label)
    if not plain:
        return leave("This field has no label we can read.")
    for pattern, why in YOURS:
        if re.search(pattern, plain, re.I):
            return leave(why, yours=True)
    for item in profile["remembered"]:
        if norm(item["question"]) == plain and not PER_JOB.search(plain):
            return give(item["answer"], "Your saved answer to this question")
    rights = work_rights(label, profile)
    if rights:
        return rights
    if re.search(r"\byears?\b", plain) and re.search(r"experience|how many|how long", plain):
        return leave("We don't guess years of experience. Count it up and type the number you can stand behind.")
    if re.search(r"salary|compensation|remuneration|\bpay\b|hourly rate", plain):
        if re.search(r"current|previous|last|present", plain):
            return leave("We never fill in what you earn now.")
        wants = profile["wants"]
        if wants["fill_pay"] and wants["pay"] and re.search(r"expect|desired|require|seeking", plain):
            return give(wants["pay"], "The pay you asked us to use")
        return leave("You haven't asked us to fill in pay.")
    contact, name = profile["contact"], profile["contact"]["name"].split()
    values = dict(contact, first=name[0] if name else "", last=" ".join(name[1:]))
    for key, pattern in CONTACT:
        if re.fullmatch(pattern, plain, re.I):
            return give(values[key], "Your contact details") if values.get(key) else leave("This isn't in your contact details yet.")
    for item in COMMON:
        if re.search(item["match"], plain, re.I):
            saved = profile["common"].get(item["id"])
            return give(saved, "Your answer to \u201c%s\u201d" % item["ask"]) if saved else leave("You haven't answered this one in Common questions.")
    return leave("We don't have an answer for this, so we left it blank.")


def can_remember(label):
    return not PER_JOB.search(label) and not any(re.search(p, norm(label), re.I) for p, _ in YOURS)


def pick(options, want):
    """The one option that means `want`, or None when there's no match or more than one."""
    tidy = lambda s: re.sub(r"\s+", " ", s or "").strip().lower()
    want = tidy(want)
    same = [o for o in options if tidy(o) == want]
    if len(same) == 1:
        return same[0]
    starts = [o for o in options if re.match(re.escape(want) + r"(?!\w)", tidy(o))] if want else []
    return starts[0] if len(starts) == 1 and not same else None
