"""Generate the voice warning clips in web/audio/ (Tamil and English).

Uses gTTS (Google Translate text-to-speech), so it needs internet once. The MP3 files are
committed, so the app never needs network to speak. The owner can replace any clip with
their own recording: keep the same file name.

    pip install -e ".[voice]"
    python scripts/make_voice.py            # only missing clips
    python scripts/make_voice.py --force    # regenerate all

Clip names: {lang}_{type}.mp3 and {lang}_{type}_{side}.mp3, with
type in pothole | speedbreaker | rough and side in left | centre | right.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "web" / "audio"

# Short phrases a rider can take in at speed. Tamil text: have a native speaker check it.
PHRASES = {
    "en": {
        "pothole": "Pothole ahead",
        "speedbreaker": "Speed breaker ahead",
        "rough": "Rough road ahead",
        "left": "on the left",
        "centre": "in the middle",
        "right": "on the right",
    },
    "ta": {
        "pothole": "முன்னால் குழி",
        "speedbreaker": "முன்னால் வேகத்தடை",
        "rough": "முன்னால் மோசமான சாலை",
        "left": "இடது பக்கம்",
        "centre": "நடுவில்",
        "right": "வலது பக்கம்",
    },
}
TYPES = ("pothole", "speedbreaker", "rough")
SIDES = ("left", "centre", "right")


def clips() -> dict[str, tuple[str, str]]:
    """File stem -> (language, text) for every clip."""
    out = {}
    for lang, words in PHRASES.items():
        for kind in TYPES:
            out[f"{lang}_{kind}"] = (lang, f"{words[kind]}.")
            for side in SIDES:
                out[f"{lang}_{kind}_{side}"] = (lang, f"{words[kind]}, {words[side]}.")
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--force", action="store_true", help="regenerate clips that exist")
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # Tamil on Windows consoles
    from gtts import gTTS

    OUT.mkdir(parents=True, exist_ok=True)
    for stem, (lang, text) in clips().items():
        path = OUT / f"{stem}.mp3"
        if path.exists() and not args.force:
            continue
        gTTS(text=text, lang=lang).save(str(path))
        print(f"{path.relative_to(ROOT)}: {text}")
    (OUT / "PHRASES.txt").write_text(
        "\n".join(f"{stem}.mp3\t{text}" for stem, (_, text) in clips().items()) + "\n",
        encoding="utf-8")


if __name__ == "__main__":
    main()
