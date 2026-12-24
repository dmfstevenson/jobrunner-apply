"""Decide what goes in a form field. The rule for everything here: if we aren't sure, leave it blank and say so."""
import re

# Always left to the person, and never saved. A guess here could be a false statement in someone's name.
YOURS = [
    (r"password|passcode|verification code|one[- ]time code", "Type passwords and codes in the form yourself."),
    (r"(?:passport|licen[cs]e|medicare|nhs|aadhaar|\bpan|\bid|identity)(?: card)? (?:no\b|num|card)|\baadhaar\b|\bpin\b|maiden name|social security|\bssn\b|tax file|\btfn\b|national (?:id|insurance)|bank (?:account|details)|\biban\b|card number", "Private ID and bank numbers are never kept here."),
    (r"\bi (?:have read|agree|accept|acknowledge|certify|confirm|declare|consent|understand|authori[sz]e)\b|by (?:ticking|checking|submitting|signing)|terms (?:and|&|of)|privacy|declaration|\bsignature\b|e-?sign", "This is a promise in your name. Read it, then answer it in the form."),
    (r"convict|criminal|offen[cs]e|guilty|felony|misdemeanou?r|(?:pending|criminal) charges?|charged with|\bprison|\bjail|incarcerat|probation order|\barrest|disciplin|dismissed|terminated|misconduct|bankrupt|litigation|investigat", "Only you can answer this one."),
    (r"non-?compete|non-?solicit|restrictive covenant|confidentiality agreement|bound by", "This is about agreements you've signed. Only you can answer it."),
    (r"disab|medical|health|(?:reasonable|workplace|special) (?:adjustment|accommodation)|adjustments? (?:for|to|during|at)|neuro ?-?di|autis|\badhd\b|dyslexi|pre-?existing|illness|injur|vaccin|\bpregnan", "It's up to you whether to answer questions about your health."),
    (r"\bgender|transgender|\btrans\b|lgbt|nationality|national origin|union member|(?:member of|belong to) (?:a |any )?(?:trade |labou?r )?union|politic|\d+ (?:years )?(?:of age )?(?:or|and) (?:older|over|above)|\bsex\b|\brace\b|ethnic|veteran|sexual|religio|pronoun|\bage\b|date of birth|birth ?date|year of birth|birthday|(?:over|under|at least) (?:the age of )?\d+(?: years)?(?: of age| old)?\W*$|years (?:old|of age)|aboriginal|indigenous|hispanic|marital", "It's up to you whether to answer this one."),
    (r"conflict of interest|related to (?:any|an|someone)|relatives?\b|family member", "Only you know this one."),
]
# These only make sense beside the question before them, so the same words on another form mean something else.
NOT_ALONE = re.compile(r"\bexplain|\bif (?:yes|no|so|not|other|applicable|you answered)|\b(?:give|provide|add|include|more|further|additional) (?:\w+ )?(?:details?|information)|please (?:specify|elaborate|describe|state|list)|^(?:details?|comments?|other|notes?|reasons?)\W*$", re.I)
PER_JOB = re.compile(r"sponsor|\bvisa\b|authori[sz]|right to work|work(?:ing)? rights|eligible to work|legally|salary|compensation|\bpay\b|remuneration|how many years|years of|why (?:do|are|would)|cover letter|citizen|immigration|\bus\b|\bour\b|\bhere\b|know anyone|\breferr|employee|worked (?:for|at|with)|previously|applied|this (?:company|role|job|position|organi[sz]ation)", re.I)
CONTACT = [
    ("first", r"(?:legal |preferred )?(?:first|given) names?"), ("last", r"(?:legal )?(?:last|family) name|surname"),
    ("name", r"(?:your )?(?:full |legal )*name|name \(?first and last\)?"), ("email", r"(?:your )?(?:personal )?e-?mail(?: address)?|(?:confirm|re-?enter) (?:your )?e-?mail(?: address)?"),
    ("phone", r"(?:your )?(?:primary |main |best )?(?:mobile|cell|phone|telephone|contact)(?: phone)?(?: number)?(?: \(?(?:including|incl\.?|with) (?:the )?country code\)?)?"),
    ("address", r"(?:street |home |postal )?address(?: line 1)?"), ("city", r"(?:current )?(?:city|town|suburb)(?: / ?town)?"),
    ("state", r"state(?: ?(?:/|or) ?(?:province|territory|region))?|province"), ("postcode", r"(?:post|postal|zip)[ -]?code|zip|zip(?: code)? ?(?:/|or) ?post(?:al)?[ -]?code|post(?:al)?(?:[ -]?code)? ?(?:/|or) ?zip(?: code)?"),
    ("country", r"country(?: of residence| ?/ ?region)?"), ("linkedin", r"(?:your )?linkedin(?: profile)?(?: (?:url|link|address))?"),
    ("place", r"(?:your )?(?:current )?location(?: \(?city\)?)?|city ?(?:,|/|and) ?state|where are you (?:based|located)"),
    ("website", r"(?:personal |your )?(?:website|portfolio)(?: url)?|website(?: ?/ ?portfolio)?"),
]
# Headings that mean the boxes below may be about another person. Kept narrow: "Store Manager" is usually the job's own title.
ASKS_PAY = re.compile(r"(?:what (?:is|are) your )?(?:(?:salary|pay|compensation|remuneration) (?:expectations?|requirements?)|(?:expected|desired|required) (?:annual |base )*(?:salary|pay|compensation|remuneration)(?: (?:per|a) (?:year|annum))?)")
SOMEONE_ELSE = re.compile(r"\breferees?\b|\breferences?\b|\breferr(?:al|ed|er)|emergency|next of kin|\b(?:previous|current|last) employer|(?:employment|work) (?:history|experience)|"
                          r"^(?:education|schools?|employers?|experience|(?:line |your |current )?(?:manager|supervisor)(?:'?s? (?:name|details|contact.*))?)\W*$|spouse", re.I)
COMMON = [
    {"id": "notice", "ask": "How much notice do you have to give?", "eg": "2 weeks", "match": r"notice period \(?in (?:days|weeks|months)\)?|(?:what is |what's )?(?:your )?(?:current )?notice period(?: (?:in|at|for) your (?:current|present) (?:role|job|position))?|how much notice (?:do|would|must) you (?:need|have)? ?(?:to )?give"},
    {"id": "start", "ask": "When could you start?", "eg": "Two weeks after an offer", "match": r"(?:desired|preferred|available) start(?:ing)? date|when (?:can|could|would) you (?:be able to |be available to )?start(?: work)?|(?:what is )?(?:your )?earliest (?:possible |available )?start(?:ing)? date|when are you available to start"},
    {"id": "relocate", "ask": "Would you move for a job?", "choices": ["Yes", "No"], "match": r"(?:are you |would you be )?(?:willing|open|able|prepared) to relocat(?:e|ing)(?: for (?:this|the|a) (?:role|job|position))?"},
    {"id": "driver", "ask": "Do you have a current driver's licence?", "choices": ["Yes", "No"], "match": r"do you (?:have|hold) an? (?:current |valid |full )*(?:driver'?s?|driving) licen[cs]e"},
    {"id": "travel", "ask": "Are you happy to travel for work?", "choices": ["Yes", "No"], "match": r"(?:are you )?(?:willing|able|happy) to travel(?: for work)?"},
    {"id": "heard", "ask": "How do you usually find jobs?", "eg": "Company website", "match": r"how did you (?:first )?(?:hear|find out|learn) about (?:us|this|(?!our\b|the\b|this\b|your\b)[\w&'.-]+(?: [\w&'.-]+){0,3}|this (?:job|role|position|opportunity|vacancy)|the (?:job|role|position))|where did you (?:hear about|find|see) (?:us|this (?:job|role|position|vacancy))"},
]
COUNTRIES = {
    "Australia": r"australia", "New Zealand": r"new zealand", "United States": r"united states|\bu\.s\.a\.?(?!\w)|\bu\.s\.?(?!\w)|\busa?\b", "Canada": r"canada",
    "United Kingdom": r"united kingdom|\bu\.k\.?(?!\w)|\buk\b|britain|northern ireland", "Ireland": r"(?<!northern )ireland", "Singapore": r"singapore", "India": r"\bindia\b",
    "Germany": r"germany", "France": r"france", "Netherlands": r"netherlands", "South Africa": r"south africa", "Philippines": r"philippines", "Malaysia": r"malaysia",
}

CURRENCY = {"australia": "aud", "new zealand": "nzd", "united states": "usd", "canada": "cad", "united kingdom": "gbp", "ireland": "eur", "germany": "eur", "france": "eur", "netherlands": "eur", "singapore": "sgd", "india": "inr", "malaysia": "myr", "philippines": "php"}


def norm(text):
    return re.sub(r"[\s*:?\u2009]+", " ", re.sub(r"\((?:required|optional)\)|\b(?:required|optional)$", "", text or "", flags=re.I)).strip().lower()


def countries_in(text):
    # "us" as a word usually means the employer ("tell us"), so the short form counts only in capitals.
    found = []
    for name, pattern in COUNTRIES.items():
        if name == "United States":
            if re.search(r"united states", text, re.I) or re.search(r"\bUSA?\b|\bU\.S\b", text):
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
                 r"do you (?:currently )?have (?:the |a |current |valid |legal |full |unrestricted )*(?:right to work|work(?:ing)? rights|authori[sz]ation to work|work authori[sz]ation)|can you legally work) (?:in|for) (?:the )?@(?: for any employer)?")
VISA = re.compile(r"(?:will|do|would) you" + NOW + r" (?:require|need)" + NOW + r" (?:an? )?(?:(?:employment |work |employer )?visa )?(?:sponsorship|sponsored)"
                  r"(?: for (?:an? )?(?:employment |work )?visa(?: status)?)? (?:to (?:legally |lawfully )?work |for (?:employment|work) |to be employed )?in (?:the )?@")


def work_rights(label, profile):
    if not re.search(r"authori[sz]|right to work|work(?:ing)? rights|eligible to work|legally|(?:permitted|entitled|allowed|able) to work|sponsor|\bvisa\b", label, re.I):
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
        if norm(item["question"]) == plain and can_remember(plain):
            return give(item["answer"], "Your saved answer to this question")
    rights = work_rights(label, profile)
    if rights:
        return rights
    if re.search(r"\byears?\b", plain) and re.search(r"experience|how many|how long", plain):
        return leave("We don't guess years of experience. Count it up and type the number you can stand behind.")
    if re.search(r"salary|compensation|remuneration|\bpay\b|hourly rate", plain):
        own = CURRENCY.get(profile["contact"].get("country", "").strip().lower())
        if own:   # "Expected salary (AUD)" is a plain question for someone in Australia
            plain = re.sub(r" (?:\(%s\)|in %s)$" % (own, own), "", plain)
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
    values = dict(contact, first=first, last=last, place=", ".join(x for x in (contact.get("city"), contact.get("state")) if x))
    for key, pattern in CONTACT:
        if re.fullmatch(pattern, plain, re.I):
            return give(values[key], "Your contact details") if values.get(key) else leave("We can't tell which part of your name is your last name. Add it in your details." if key in ("first", "last") and contact["name"] else "This isn't in your contact details yet.")
    now = next((j for j in profile["jobs"] if re.search(r"present|current|\bnow\b", j.get("dates", ""), re.I)), None)
    for key, pattern in (("company", r"(?:your )?current (?:company|employer|organi[sz]ation)(?: name)?"), ("title", r"(?:your )?current (?:job |role |position )?(?:title|role|position)")):
        if re.fullmatch(pattern, plain):
            return give(now[key], "The job you said you're in now") if now and now.get(key) else leave("Your details don't show a job you're in now.")
    for item in COMMON:
        if re.fullmatch(item["match"], plain.replace("\u2019", "'"), re.I):
            saved = profile["common"].get(item["id"])
            unit = re.search(r"\(?in (day|week|month)s\)?$", plain) if item["id"] == "notice" else None
            if saved and unit:   # the box wants a bare number, and only in its own unit
                same = re.fullmatch(r"(\d+) %ss?" % unit[1], saved.strip().lower())
                return give(same[1], "Your answer to \u201c%s\u201d" % item["ask"]) if same else leave("This wants your notice as a number of %ss. Please work it out yourself." % unit[1])
            return give(saved, "Your answer to \u201c%s\u201d" % item["ask"]) if saved else leave("You haven't answered this one in Common questions.")
    return leave("We don't have an answer for this, so we left it blank.")


def private(label):
    return any(re.search(p, norm(label), re.I) for p, _ in YOURS)


def can_remember(label):
    return not PER_JOB.search(label) and not NOT_ALONE.search(label) and not private(label)


def keep(row, job=""):
    """May this row go in the saved copy? A plain "Details" box under "Criminal history" is as private as the question above it."""
    label, about = row.get("label") or "", norm(row.get("section"))
    if row.get("kind") in ("password", "checkbox") or not norm(label) or private(label):
        return False
    # The heading can also be the job's own title, such as "Health Services Officer".
    return not about or about in norm(job) or norm(job) and norm(job) in about or not private(about)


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
