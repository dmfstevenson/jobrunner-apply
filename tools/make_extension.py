"""Copy the field reader into the browser button, so both read a form the same way."""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
NOTE = "// Made by tools/make_extension.py from jobrunner_apply/fields.js. Change that one, then run the tool.\n"


def made():
    return NOTE + "(" + (ROOT / "jobrunner_apply/fields.js").read_text(encoding="utf-8").strip() + ")()\n"


if __name__ == "__main__":
    (ROOT / "extension/fields.js").write_text(made(), encoding="utf-8")
    print("extension/fields.js is up to date.")
