"""Start this from an AI assistant so it can talk to the app. See docs/AI.md."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from jobrunner_apply.helper import main  # noqa: E402

main()
