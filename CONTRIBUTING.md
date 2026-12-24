# Helping out

## Tell us about a form

Open an issue with the name of the form system if you know it, the question that went wrong, and what happened. **Don't include your own details,** and check any screenshot before you post it.

## Change the code

```bash
python3 -m venv .venv
.venv/bin/pip install -e .
.venv/bin/python -m unittest discover tests
.venv/bin/python tools/check_words.py
```

If the tests can't find your browser, set `JOBRUNNER_BROWSER` to its full path.

Three rules don't bend:

1. The person presses Submit. Don't add code that does.
2. If the answer isn't something the person told us, leave it blank.
3. We stay off sites whose rules say no. See [docs/SITES.md](docs/SITES.md).

If you change `jobrunner_apply/fields.js`, run `python tools/make_extension.py` so the browser button matches.

AI assistants working on the code should read [AGENTS.md](AGENTS.md).

Only use made-up people in tests and pictures. Robin Hale is ours.

## Translate it

Copy `jobrunner_apply/web/lang/es.json`, keep the English on the left, and put your language on the right. Leave out anything you aren't sure of and it'll stay in English. Then add the file to `PAGES` in `server.py` and to the language list in `index.html`.

## How we write

Say it the way you'd say it to a friend at the kitchen table. Short sentences and everyday words. No sales talk. `tools/check_words.py` catches the worst of it.
