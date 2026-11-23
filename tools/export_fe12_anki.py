#!/usr/bin/env python3
"""Export FE12's vocab list as an Anki-importable flashcard file.

Reads study/fe12/vocab.txt (key|reading|meaning) and writes
study/fe12/anki.txt as a plain tab-separated Front/Back file. In Anki:
File > Import..., pick this file, Type: Basic, Fields separated by: Tab.
Field 1 (Front) is the word + reading, field 2 (Back) is the meaning - no
HTML, so it imports cleanly as plain text cards.

Re-run this any time study/fe12/vocab.txt grows, to keep the deck in sync.

    python3 tools/export_fe12_anki.py
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VOCAB = ROOT / "study" / "fe12" / "vocab.txt"
OUT = ROOT / "study" / "fe12" / "anki.txt"


def main():
    rows = []
    for line in VOCAB.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        parts = [p.strip() for p in line.split("|")]
        if len(parts) != 3:
            continue
        key, reading, meaning = parts
        word = key.split("#")[0]
        front = f"{word}（{reading}）" if reading and reading != word else word
        back = meaning.replace("\t", " ")
        rows.append(f"{front}\t{back}")
    OUT.write_text(
        "#separator:tab\n#html:false\n#columns:Front\tBack\n" + "\n".join(rows) + "\n",
        encoding="utf-8")
    print(f"wrote {len(rows)} cards to {OUT}")


if __name__ == "__main__":
    main()
