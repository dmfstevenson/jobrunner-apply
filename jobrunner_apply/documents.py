"""Make a plain one-column resume and a letter, in PDF and Word. Job sites read this layout more reliably than a designed one."""
import html
import re

from docx import Document
from docx.shared import Mm, Pt

from . import store

CSS = """body{font:10.5pt/1.45 Arial,Helvetica,sans-serif;color:#111;margin:0}h1{font-size:19pt;margin:0 0 4pt}h2{font-size:12pt;margin:16pt 0 6pt;padding-bottom:3pt;border-bottom:1px solid #777}
h3{font-size:10.5pt;margin:10pt 0 0}p{margin:0 0 5pt}ul{margin:3pt 0 6pt 15pt;padding:0}li{margin:0 0 3pt}h2,h3{break-after:avoid}.pre{white-space:pre-wrap}"""


def contact_line(profile):
    c = profile["contact"]
    place = ", ".join(x for x in (c["city"], c["state"], c["country"]) if x)
    return " | ".join(x for x in (place, c["phone"], c["email"], c["linkedin"], c["website"]) if x)


def resume_parts(profile):
    """[(heading, [(kind, text)])]; only lines the person has confirmed."""
    parts = []
    if profile["summary"]:
        parts.append(("Summary", [("p", profile["summary"])]))
    work = []
    for job in profile["jobs"]:
        work.append(("h3", job.get("title") or job.get("company", "")))
        under = [x for x in ((job.get("company") if job.get("title") else ""), job.get("dates")) if x]
        work += [("p", x) for x in under]
        work += [("li", p["text"]) for p in job.get("points", []) if p.get("ok")]
    if work:
        parts.append(("Experience", work))
    if profile["skills"]:
        parts.append(("Skills", [("p", ", ".join(profile["skills"]))]))
    if profile["education"]:
        parts.append(("Education and training", [("li", x) for x in profile["education"]]))
    return parts


def page(title, inside):
    return '<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>%s</title><style>%s</style></head><body>%s</body></html>' % (html.escape(title), CSS, inside)


def resume_html(profile):
    e, out = html.escape, []
    out.append("<h1>%s</h1><p>%s</p>" % (e(profile["contact"]["name"]), e(contact_line(profile))))
    for head, rows in resume_parts(profile):
        out.append("<h2>%s</h2>" % e(head))
        body = "".join("<%s>%s</%s>" % (kind, e(text), kind) for kind, text in rows)
        out.append(re.sub(r"((?:<li>.*?</li>)+)", r"<ul>\1</ul>", body))
    return page(profile["contact"]["name"] + " resume", "".join(out))


def _word(profile):
    doc = Document()
    part = doc.sections[0]
    part.page_width, part.page_height = (Mm(210), Mm(297)) if profile["wants"]["paper"] == "A4" else (Mm(215.9), Mm(279.4))
    part.left_margin = part.right_margin = Mm(18)
    part.top_margin = part.bottom_margin = Mm(16)
    doc.styles["Normal"].font.name, doc.styles["Normal"].font.size = "Arial", Pt(10.5)
    top = doc.add_paragraph().add_run(profile["contact"]["name"])
    top.bold, top.font.size = True, Pt(18)
    doc.add_paragraph(contact_line(profile))
    return doc


def safe(text):
    return re.sub(r"[^\w-]+", "_", text).strip("_")[:60] or "file"


def make_resume(profile, window):
    name = safe(profile["contact"]["name"]) + "_Resume"
    base = store.files()
    doc = _word(profile)
    for head, rows in resume_parts(profile):
        doc.add_heading(head, level=2)
        for kind, text in rows:
            if kind == "h3":
                doc.add_paragraph().add_run(text).bold = True
            else:
                doc.add_paragraph(text, style="List Bullet" if kind == "li" else None)
    doc.save(base / (name + ".docx"))
    window.pdf(resume_html(profile), base / (name + ".pdf"), profile["wants"]["paper"])
    return [name + ".pdf", name + ".docx"]


def make_letter(profile, window, company, text):
    name = "%s_Letter_%s" % (safe(profile["contact"]["name"]), safe(company or "job"))
    base = store.files()
    doc = _word(profile)
    for part in text.split("\n\n"):
        doc.add_paragraph(part)
    doc.save(base / (name + ".docx"))
    body = "<h1>%s</h1><p>%s</p><br>" % (html.escape(profile["contact"]["name"]), html.escape(contact_line(profile)))
    body += "".join('<p class="pre">%s</p>' % html.escape(p) for p in text.split("\n\n"))
    window.pdf(page("Letter", body), base / (name + ".pdf"), profile["wants"]["paper"])
    return [name + ".pdf", name + ".docx"]
