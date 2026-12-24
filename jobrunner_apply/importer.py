"""Read a resume and copy its details out for the person to check. Nothing here is treated as true until they confirm it."""
import io
import re

EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
PHONE = re.compile(r"(?<![\w/])\+?\(?\d[\d ().-]{7,17}\d(?![\w/])")
LINK = re.compile(r"(?:https?://)?(?:www\.)?[a-z0-9-]+(?:\.[a-z0-9-]+)+(?:/[^\s|,]*)?", re.I)
MONTH = r"(?:spring|summer|autumn|fall|winter|jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+"
WHEN = r"(?:(?:%s|\d{1,2}/)?(?:19|20)\d\d|%s'?\d\d)" % (MONTH, MONTH)
DATES = re.compile(r"\(?\b(%s\s*(?:-|\u2013|\u2014|to)\s*(?:%s|\d\d(?=\s*(?:[),|]|$))|present|now|current|today))\)?" % (WHEN, WHEN), re.I)
ONE_DATE = re.compile(r"(?:^|[,|(]\s*|\s{2,}|\s[-\u2013]\s)(%s)\)?$" % WHEN, re.I)   # "Cook, Red Pan Cafe, 2019"
PLACE = re.compile(r"[A-Z][\w .'-]+, ?(?:[A-Z]{2,3}|Australia|New Zealand|Canada|Ireland|India|Singapore|Malaysia|Philippines|Germany|France|Netherlands|South Africa|United Kingdom|United States|Victoria|Queensland|New South Wales)(?:,? ?\d{4,5})?")
# Words that show a line is a job title. People are called Cook and Baker too, so names are checked against the shorter list.
RANK = r"manager|leader|engineer|assistant|officer|supervisor|coordinator|director|analyst|consultant|administrator|specialist|technician|developer|accountant|representative|associate|operator|storeperson|receptionist"
ROLE = re.compile(r"\b(?:%s|lead|driver|cook|chef|nurse|teacher|clerk|cleaner|baker|waiter|waitress|barista|picker|packer|labourer|laborer|electrician|plumber|carpenter|designer|intern|trainee|apprentice|cashier|carer|architect|head of)\b" % RANK, re.I)
BULLET = re.compile(r"^\s*(?:[\u2022\u25cf\u25aa\u00b7\u2023\uf0b7*]|[-\u2013]\s)\s*")
HEADS = {
    "summary": r"(professional )?summary|profile|about( me)?|objective|career (summary|objective|overview|profile)|personal statement|overview",
    "jobs": r"((relevant|recent|other|additional|previous|paid|volunteer|industry|work|professional|employment|career|job) (and |& )?){0,2}(experience|history)|employment|work|positions held",
    "skills": r"(key |core |technical )?(skills|competencies|capabilities|strengths)( (and|&) \w+)?",
    "education": r"education( (and|&) \w+)?|qualifications|training|certifications?|licen[cs]es?( (and|&) \w+)?|tickets",
    "other": r"references|referees|interests|hobbies|languages|volunteer\w*|awards|publications|projects",
}


def read_file(name, raw):
    kind = name.lower().rsplit(".", 1)[-1]
    if kind == "pdf":
        from pypdf import PdfReader
        return "\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(raw)).pages)
    if kind == "docx":
        from docx import Document
        doc = Document(io.BytesIO(raw))
        lines = []
        for block in doc.iter_inner_content():
            if hasattr(block, "rows"):
                for row in block.rows:
                    seen = []
                    for cell in row.cells:
                        if cell._tc not in seen:
                            seen.append(cell._tc)
                            lines += cell.text.split("\n")
            else:
                bullet = "List" in (block.style.name or "") or block._p.find(".//{*}numPr") is not None
                lines.append(("\u2022 " if bullet and block.text.strip() else "") + block.text)
        return "\n".join(lines)
    if kind in ("txt", "md"):
        return raw.decode("utf-8", "replace")
    raise ValueError("We can read PDF, Word (.docx) and text files. Save your resume as one of those, or paste the text.")


def heading(line):
    text = line.strip().strip(":#* ").lower()
    if len(text) > 40:
        return None
    return next((key for key, pattern in HEADS.items() if re.fullmatch(pattern, text)), None)


def tidy(text):
    """One entry per line, with lines that a PDF wrapped joined back to the bullet they belong to."""
    lines = []
    for raw in text.replace("\r", "").replace("\u00a0", " ").split("\n"):
        line = re.sub(r"\s+", " ", raw).strip()
        if not line:
            lines.append("")
            continue
        last = lines[-1] if lines else ""
        wrapped = last and BULLET.match(last) and not BULLET.match(line) and not heading(line) and not DATES.search(line) and (line[0].islower() or line[0].isdigit() and not last.endswith((".", "!", ";")) and not re.match(r"(?:19|20)\d\d\b", line))
        if wrapped:
            lines[-1] = last + " " + line
        else:
            lines.append(line)
    return lines


def split_role(text):
    text = text.strip(" ,|-\u2013\u2014\u00b7")
    for mark in (" | ", " \u00b7 ", " at ", " \u2013 ", " \u2014 ", " - ", ", "):
        if mark in text:
            first, rest = text.split(mark, 1)
            return first.strip(), rest.strip()
    return text, ""


def from_linkedin(text):
    return bool(re.search(r"linkedin\.com/in/", text, re.I) and re.search(r"^\s*(Top Skills|Page \d+ of \d+)\s*$", text, re.M))


def parse_linkedin(text):
    """The PDF that LinkedIn saves of your own profile. The company comes first, then the title, then the dates."""
    lines = [re.sub(r"\s+", " ", x).strip() for x in text.replace("\u00a0", " ").split("\n")]
    lines = [x for x in lines if x and not re.fullmatch(r"Page \d+ of \d+", x)]
    out = {"contact": {}, "summary": "", "jobs": [], "skills": [], "education": [], "resume_text": "\n".join(lines)}
    whole, long = " ".join(lines), re.compile(r"(?:\d+ (?:years?|months?|yrs?|mos?) ?)+")
    link, email = re.search(r"(?:www\.)?linkedin\.com/in/[\w%-]+(?: ?-? ?[\w%-]+(?= \(LinkedIn\)))?", whole, re.I), EMAIL.search(whole)
    out["contact"]["linkedin"] = link.group(0).replace(" ", "") if link else ""
    out["contact"]["email"] = email.group(0) if email else ""
    heads = {"top skills": "skills", "certifications": "education", "education": "education", "summary": "summary", "experience": "jobs",
             "languages": "other", "honors-awards": "other", "publications": "other", "contact": "other"}
    part, block = "other", []
    for line in lines:
        if line.lower() in heads:
            part = heads[line.lower()]
        elif part == "summary":
            out["summary"] = (out["summary"] + " " + line).strip()
        elif part == "jobs":
            block.append(line)
        elif part == "skills" and len(out["skills"]) < 3:
            out["skills"].append(line)
        elif part == "education":
            out["education"].append(line)
    spots = [i for i, line in enumerate(block) if DATES.match(line)]
    slug = re.sub(r"\W", "", out["contact"]["linkedin"].split("/in/")[-1]).lower()   # the link usually has the person's name in it
    out["contact"]["name"] = next((x for x in lines if 2 <= len(x.split()) <= 5 and "/" not in x and slug.startswith(re.sub(r"\W", "", x).lower())), "")
    if out["contact"]["name"] in out["skills"]:
        del out["skills"][out["skills"].index(out["contact"]["name"]):]
    group = ""
    for n, spot in enumerate(spots):
        title = block[spot - 1] if spot else ""
        above = block[spot - 2] if spot > 1 else ""
        used = 2
        if long.fullmatch(above) and spot > 2:
            group, used = block[spot - 3], 3
        elif group and (above.endswith((".", "!", ";")) or PLACE.fullmatch(above) or re.search(r"\b(?!and\b|the\b|for\b)[a-z]{3,}\b", above)):
            used = 1   # another job at the same company
        else:
            group = above
        if n:
            tail = out["jobs"][-1]["points"]
            del tail[max(0, len(tail) - used):]
        body = block[spot + 1:spots[n + 1] if n + 1 < len(spots) else None]
        if body and len(body[0]) < 60 and "," in body[0] and not body[0].endswith("."):
            body = body[1:]
        out["jobs"].append({"title": title, "company": group, "dates": DATES.match(block[spot]).group(1), "points": [{"text": BULLET.sub("", x), "ok": False} for x in body]})
    return out


def merge(profile, found):
    """Add what's new and leave what the person already has alone."""
    for key, value in found["contact"].items():
        profile["contact"][key] = profile["contact"].get(key) or value
    profile["summary"] = profile["summary"] or found["summary"]
    flat = lambda job: (re.sub(r"\W+", "", ((job.get("company") or "") + (job.get("title") or "")).lower()), tuple(re.findall(r"(?:19|20)\d\d", job.get("dates") or "")))
    have = {flat(j) for j in profile["jobs"]}
    fresh = [j for j in found["jobs"] if flat(j) not in have]
    profile["jobs"] += fresh
    for key in ("skills", "education"):
        known = {x.lower() for x in profile[key]}
        profile[key] += [x for x in found[key] if x.lower() not in known]
    return len(fresh)


def parse(text):
    if from_linkedin(text):
        return parse_linkedin(text)
    lines = tidy(text)
    body = "\n".join(lines)
    out = {"contact": {}, "summary": "", "jobs": [], "skills": [], "education": [], "resume_text": body.strip()}
    contact = out["contact"]
    email, phone = EMAIL.search(body), None
    for m in PHONE.finditer("\n".join(lines[:15])):
        if not DATES.search(m.group(0)) and 8 <= len(re.sub(r"\D", "", m.group(0))) <= 15:
            phone = m
            break
    contact["email"] = email.group(0) if email else ""
    contact["phone"] = phone.group(0).strip() if phone else ""
    for m in LINK.finditer(re.sub(EMAIL, " ", "\n".join(lines[:15]))):
        if "linkedin." in m.group(0).lower():
            contact.setdefault("linkedin", m.group(0))
        elif re.search(r"\.(com|net|org|io|dev|me|co|au|uk|nz|ca)\b", m.group(0), re.I):
            contact.setdefault("website", m.group(0))
    top = [x for x in lines[:6] if not re.search(r"\b(?:%s)\b" % RANK, x, re.I)] + lines[:6]   # a job title can sit above the name
    for line in top:
        words = line.split()
        if 2 <= len(words) <= 5 and not re.search(r"[\d@/:]", line) and not heading(line) and not re.search(r"resume|r\u00e9sum\u00e9|curriculum|vitae", line, re.I):
            contact["name"] = line.title() if line.isupper() else line
            break

    part, job, held, out["skipped"], left = None, None, [], [], False
    for line in lines:
        kind = heading(line) if line else None
        if kind:
            if job:
                job["points"] += [{"text": x, "ok": False} for x in held]
            part, job, held = kind, None, []
            if kind == "other":
                out["skipped"].append(line.strip(":#* ").capitalize())
            continue
        if not line or part in (None, "other"):
            continue
        plain = BULLET.sub("", line).strip()
        if part == "summary":
            out["summary"] = (out["summary"] + " " + plain).strip()
        elif part == "skills":
            plain = re.sub(r"^[A-Z][\w &/]{2,25}:\s*", "", plain)
            out["skills"] += [s.strip(" .") for s in re.split(r"[,;|\u2022\u00b7]", plain) if s.strip(" .")]
        elif part == "education":
            out["education"].append(plain)
        elif part == "jobs":
            dates = DATES.search(line) or (ONE_DATE.search(line) if len(line) < 90 else None)
            if dates and not BULLET.match(line):
                rest = (line[:dates.start()] + " " + line[dates.end():]).strip(" ,|-\u2013\u2014\u00b7")
                title, company = split_role(rest) if rest else ("", "")
                left = left or not rest and not held and not job   # dates down the left side, so the title comes after them
                if left and not rest:
                    if job:
                        job["points"] += [{"text": x, "ok": False} for x in held]
                    job, held = {"title": "", "company": "", "dates": dates.group(1), "points": [], "open": True}, []
                    out["jobs"].append(job)
                    continue
                if len(held) > 1 and PLACE.fullmatch(held[-1]):
                    held.pop()
                if held and not rest:
                    use = held[-2:] if len(held) == 1 or not job or len(held[-2]) < 60 else held[-1:]
                    title, company = split_role(use[0]) if len(use) == 1 else (use[0], use[1])
                elif held and not company and (not job or job["points"] and len(held) == 1 and len(held[0]) < 60 and not held[0].endswith(".")):
                    use = held[-1:]
                    title, company = use[0], title
                else:
                    use = []
                if job:   # lines without a bullet that came before this job belong to the last one
                    job["points"] += [{"text": x, "ok": False} for x in held[:len(held) - len(use)]]
                job = {"title": title, "company": company, "dates": dates.group(1), "points": [], "open": not company}
                out["jobs"].append(job)
                held = []
            elif BULLET.match(line) and job:
                job["points"].append({"text": plain, "ok": False})
                job["open"] = False
            elif job and job.get("open") and not job["title"]:
                job["title"], job["company"] = split_role(plain)
                job["open"] = not job["company"]
            elif job and job.pop("open", False):
                job["company"] = plain
            elif job and (len(plain) > 70 or (plain.endswith(".") and len(plain) > 25)):
                job["points"].append({"text": plain, "ok": False})
            else:
                held.append(plain)
    if job:
        job["points"] += [{"text": x, "ok": False} for x in held]
    for job in out["jobs"]:
        job.pop("open", None)
        job["company"] = job["company"].split(" | ")[0]   # "Title | Company | Place | Dates"
        if ROLE.search(job["company"]) and not ROLE.search(job["title"]) and job["title"]:
            job["title"], job["company"] = job["company"], job["title"]   # some people put the company first
    out["skills"] = list(dict.fromkeys(out["skills"]))[:60]
    return out
