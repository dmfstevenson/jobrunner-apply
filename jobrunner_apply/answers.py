"""Decide what goes in a form field. The rule for everything here: if we aren't sure, leave it blank and say so."""
import re

# Always left to the person, and never saved. A guess here could be a false statement in someone's name.
YOURS = [
    (r"password|passcode|verification code|one[- ]time code", "Type passwords and codes in the form yourself."),
    (r"(?:passport|licen[cs]e|medicare|nhs|aadhaar|\bpan|\bid|identity)(?: card)? (?:no\b|num|card)|\baadhaar\b|\bpin\b|maiden name|social security|\bssn\b|tax file|\btfn\b|national (?:id|insurance)|bank (?:account|details)|\biban\b|card number", "Private ID and bank numbers are never kept here."),
    (r"\bi (?:have read|agree|accept|acknowledge|certify|confirm|declare|consent|understand|authori[sz]e)\b|by (?:ticking|checking|submitting|signing)|terms (?:and|&|of)|privacy|declaration|\bsignature\b|e-?sign", "This is a promise in your name. Read it, then answer it in the form."),
    (r"convict|criminal|offen[cs]e|\barrest|disciplin|dismissed|terminated|misconduct|bankrupt|litigation|investigat", "Only you can answer this one."),
    (r"non-?compete|non-?solicit|restrictive covenant|confidentiality agreement|bound by", "This is about agreements you've signed. Only you can answer it."),
    (r"disab|medical|health|injur|vaccin|\bpregnan", "It's up to you whether to answer questions about your health."),
    (r"\bgender|\bsex\b|\brace\b|ethnic|veteran|sexual|religio|pronoun|\bage\b|date of birth|birth ?date|year of birth|birthday|(?:over|under|at least) (?:the age of )?\d+(?: years)?(?: of age| old)?\W*$|years (?:old|of age)|aboriginal|indigenous|hispanic|marital", "It's up to you whether to answer this one."),
    (r"conflict of interest|related to (?:any|an|someone)|relatives?\b|family member", "Only you know this one."),
]
PER_JOB = re.compile(r"sponsor|\bvisa\b|authori[sz]|right to work|work rights|eligible to work|legally|salary|compensation|\bpay\b|remuneration|how many years|years of|why (?:do|are|would)|cover letter|citizen|immigration|\bus\b|\bour\b|\bhere\b|know anyone|\breferr|employee|worked (?:for|at|with)|previously|applied|this (?:company|role|job|position|organi[sz]ation)", re.I)
CONTACT = [
    ("first", r"(?:legal |preferred )?(?:first|given) names?"), ("last", r"(?:legal )?(?:last|family) name|surname"),
    ("name", r"(?:your )?(?:full |legal )*name|name \(?first and last\)?"), ("email", r"(?:your )?e-?mail(?: address)?|(?:confirm|re-?enter) (?:your )?e-?mail(?: address)?"),
    ("phone", r"(?:your )?(?:mobile|cell|phone|telephone|contact)(?: phone)?(?: number)?"),
    ("address", r"(?:street |home |postal )?address(?: line 1)?"), ("city", r"(?:current )?(?:city|town|suburb)(?: / ?town)?"),
    ("state", r"state(?: ?(?:/|or) ?(?:province|territory))?|province"), ("postcode", r"(?:post|postal|zip)[ -]?(?:code)?"),
    ("country", r"country(?: of residence)?"), ("linkedin", r"linkedin(?: profile)?(?: url)?"),
    ("website", r"(?:personal |your )?(?:website|portfolio)(?: url)?|website(?: ?/ ?portfolio)?"),
]
# Headings that mean the boxes below may be about another person. Kept narrow: "Store Manager" is usually the job's own title.
ASKS_PAY = re.compile(r"(?:what (?:is|are) your )?(?:(?:salary|pay|compensation|remuneration) (?:expectations?|requirements?)|(?:expected|desired|required) (?:annual |base )*(?:salary|pay|compensation|remuneration)(?: (?:per|a) (?:year|annum))?)")
SOMEONE_ELSE = re.compile(r"\breferees?\b|\breferences?\b|\breferr(?:al|ed|er)|emergency|next of kin|\b(?:previous|current|last) employer|(?:employment|work) (?:history|experience)|"
                          r"^(?:education|schools?|employers?|experience|(?:line |your |current )?(?:manager|supervisor)(?:'?s? (?:name|details|contact.*))?)\W*$|spouse", re.I)
COMMON = [
    {"id": "notice", "ask": "How much notice do you have to give?", "eg": "2 weeks", "match": r"(?:what is |what's )?(?:your )?(?:current )?notice period(?: (?:in|at|for) your (?:current|present) (?:role|job|position))?|how much notice (?:do|would|must) you (?:need|have)? ?(?:to )?give"},
    {"id": "start", "ask": "When could you start?", "eg": "Two weeks after an offer", "match": r"when (?:can|could|would) you (?:be able to |be available to )?start(?: work)?|(?:what is )?(?:your )?earliest (?:possible |available )?start(?:ing)? date|when are you available to start"},
    {"id": "relocate", "ask": "Would you move for a job?", "choices": ["Yes", "No"], "match": r"(?:are you |would you be )?(?:willing|open|able|prepared) to relocat(?:e|ing)(?: for (?:this|the|a) (?:role|job|position))?"},
    {"id": "driver", "ask": "Do you have a current driver's licence?", "choices": ["Yes", "No"], "match": r"do you (?:have|hold) an? (?:current |valid |full )*(?:driver'?s?|driving) licen[cs]e"},
    {"id": "travel", "ask": "Are you happy to travel for work?", "choices": ["Yes", "No"], "match": r"(?:are you )?(?:willing|able|happy) to travel(?: for work)?"},
    {"id": "heard", "ask": "How do you usually find jobs?", "eg": "Company website", "match": r"how did you (?:hear|find out|learn) about (?:us|this|this (?:job|role|position|opportunity|vacancy)|the (?:job|role|position))|where did you (?:hear about|find|see) (?:us|this (?:job|role|position|vacancy))"},
]
COUNTRIES = {
    "Australia": r"australia", "New Zealand": r"new zealand", "United States": r"united states|\bu\.?s\.?a?\b(?!\w)", "Canada": r"canada",
    "United Kingdom": r"united kingdom|\bu\.?k\.?\b|britain|northern ireland", "Ireland": r"(?<!northern )ireland", "Singapore": r"singapore", "India": r"\bindia\b",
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


# Only these wordings get an answer. "Has your right to work ever been revoked?" looks close and means something else, so anything not here stays blank.
NOW = r"(?:,? ?now,? (?:or|and/or) in the future,?| currently)?"
CAN = re.compile(r"(?:are you (?:currently |legally |lawfully )*(?:authori[sz]ed|eligible|entitled|permitted|allowed|able) to (?:legally |lawfully )?work|"
                 r"do you (?:currently )?have (?:the |a |current |valid |legal )*(?:right to work|work rights|authori[sz]ation to work|work authori[sz]ation)|can you legally work) (?:in|for) (?:the )?@")
VISA = re.compile(r"(?:will|do|would) you" + NOW + r" (?:require|need)" + NOW + r" (?:an? )?(?:(?:employment |work |employer )?visa )?(?:sponsorship|sponsored)"
                  r"(?: for (?:an? )?(?:employment |work )?visa(?: status)?)? (?:to (?:legally |lawfully )?work |for (?:employment|work) |to be employed )?in (?:the )?@")


def work_rights(label, profile):
    if not re.search(r"authori[sz]|right to work|work rights|eligible to work|legally|(?:permitted|entitled|allowed|able) to work|sponsor|\bvisa\b", label, re.I):
        return None
    named = countries_in(label)
    if len(named) != 1:
        return leave("This is about the right to work, but it doesn't name one country we recognise. Please answer it yourself.")
    plain = re.sub(COUNTRIES[named[0]] + r"(?: of america)?", "@", norm(label), flags=re.I)
    can, visa = CAN.fullmatch(plain), VISA.fullmatch(plain)
    if not can and not visa:
        return leave("This is about the right to work, but it isn't worded in a way we're sure of. Read it closely and answer it yourself.")
    if named[0] not in profile["work_countries"]:
        return leave("You haven't told us you can work in %s, so we left this blank." % named[0])
    return give("Yes" if can else "No", "You said you can work in %s without a visa" % named[0])


def split_name(contact):
    """First and last name. With three or more words we can't tell where to split, so the person says which part is the last name."""
    words, last = contact["name"].split(), contact.get("last", "").strip()
    if last and contact["name"].lower().endswith(" " + last.lower()):
        return contact["name"][:-len(last)].strip(), last
    return (words[0], words[1]) if len(words) == 2 else (words[0] if len(words) == 1 else "", "")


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
        if re.search(r"hour|\bday|dai?ly|week|month|\b(?:aud|usd|nzd|cad|gbp|eur|sgd|inr|myr|php)\b|[$\u00a3\u20ac]", plain):
            return leave("This asks for pay in its own way, by the hour or in a named currency. Please work it out yourself.")
        if re.search(r"current|previous|last|present", plain):
            return leave("We never fill in what you earn now.")
        wants = profile["wants"]
        if wants["fill_pay"] and wants["pay"] and ASKS_PAY.fullmatch(plain):
            return give(wants["pay"], "The pay you asked us to use")
        return leave("We only fill in pay when you've asked us to and the question is a plain one.")
    contact = profile["contact"]
    first, last = split_name(contact)
    values = dict(contact, first=first, last=last)
    for key, pattern in CONTACT:
        if re.fullmatch(pattern, plain, re.I):
            return give(values[key], "Your contact details") if values.get(key) else leave("We can't tell which part of your name is your last name. Add it in your details." if key in ("first", "last") and contact["name"] else "This isn't in your contact details yet.")
    for item in COMMON:
        if re.fullmatch(item["match"], plain.replace("\u2019", "'"), re.I):
            saved = profile["common"].get(item["id"])
            return give(saved, "Your answer to \u201c%s\u201d" % item["ask"]) if saved else leave("You haven't answered this one in Common questions.")
    return leave("We don't have an answer for this, so we left it blank.")


def private(label):
    return any(re.search(p, norm(label), re.I) for p, _ in YOURS)


def can_remember(label):
    return not PER_JOB.search(label) and not private(label)


def decide(rows, profile):
    """answer() for a whole page. Someone else's name and phone number often sit under a heading like Referee."""
    out, used = [], set()
    for row in rows:
        found = answer(row["label"], profile)
        plain, about = norm(row["label"]), row.get("section") or ""
        kind = next((k for k, p in CONTACT if re.fullmatch(p, plain, re.I)), None)
        if found["why"] == "The pay you asked us to use" and row.get("kind", "text") != "text":
            found = leave("This asks about pay with set choices. Please pick one yourself.")
        if kind and found["value"] is not None:
            if SOMEONE_ELSE.search(about):
                found = leave("This is under \u201c%s\u201d, so it may not be about you. Please fill it in yourself." % about[:60])
            elif kind in used and not re.match(r"confirm|re-?enter", plain):
                found = leave("The form asks for this twice, and the second one may not be about you. Please fill it in yourself.")
            used.add(kind)
        out.append(found)
    return out


SAME = [{"united states", "united states of america", "usa", "us", "u.s.", "u.s.a."}, {"united kingdom", "uk", "u.k.", "great britain"}]


def pick(options, want):
    """The one option that says exactly `want`. "Yes, with a visa" isn't "Yes", so a near match is left to the person."""
    tidy = lambda s: re.sub(r"\s+", " ", s or "").strip().lower()
    names = next((group for group in SAME if tidy(want) in group), {tidy(want)})
    same = [o for o in options if tidy(o) in names]
    return same[0] if len(same) == 1 and tidy(want) else None
