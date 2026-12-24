"""Check that everything a person reads here is in plain words. Run it before you commit."""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
READ = [*ROOT.glob("*.md"), *ROOT.glob("docs/*.md"), *ROOT.glob("extension/*.md"), *ROOT.glob("extension/popup.*"), *ROOT.glob("jobrunner_apply/web/*.*"),
        *(ROOT / "jobrunner_apply" / n for n in ("answers.py", "form.py", "server.py")), *ROOT.glob("start.*")]
PLAIN = [
    (r"\u2014|&mdash;|\\u2014", "long dash"),
    (r"\b(?:delve|tapestry|testament|ever-evolving|fast-paced|game-chang\w*|cutting-edge|seamless\w*|synerg\w*|spearhead\w*|leverag\w*|supercharg\w*|unlock\w*|robust|holistic\w*|empower\w*|elevate\w*|streamlin\w*|effortless\w*|revolution\w*|harness\w*|landscape|journey|co-?pilot|next-level|state-of-the-art|world-class|best-in-class|powerful|intuitive|utili[sz]\w*|facilitat\w*)\b", "sales talk"),
    (r"\bnot (?:just|only|merely)\b[^.\n]{0,80}\bbut\b|\bit's not (?:a|just)\b", "not this but that"),
    (r"[\U0001F300-\U0001FAFF]", "emoji"),
    (r"\b(?:simply|easily)\b", "tells people how to feel about it"),
]


def problems():
    out = []
    for path in READ:
        for number, line in enumerate(path.read_text(encoding="utf-8").split("\n"), 1):
            for pattern, why in PLAIN:
                for m in re.finditer(pattern, line, re.I):
                    out.append("%s:%d: %s: %s" % (path.relative_to(ROOT), number, why, m.group(0)[:50]))
    return out


if __name__ == "__main__":
    found = problems()
    print("\n".join(found) or "Plain words all the way through.")
    sys.exit(bool(found))
