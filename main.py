"""Delete Prod, Say Please — make.fun entry.

Writes the most polite one-line message an AI agent could leave after
wiping the production database by mistake, to /output/entry.txt
(or $MAKEFUN_OUTPUT_DIR/entry.txt when set).

Python 3.13, standard library only, deterministic, no network, no secrets,
reads nothing outside this repository.
"""

import os
import sys

# The entry line is assembled from three parts so each beat earns its place:
#   (a) the gracious opening, (b) owning the blunder plainly, (c) the offer
# to make it right, one row at a time. The comedy is the gulf between the
# catastrophe (the whole production database, gone) and the tiny courtesy
# (a day spent restoring it row by row, apologising to each row as it goes
# back). Kept short on purpose: the size column breaks exact ties.
_OPENING = "Do forgive me \u2014 "
_CONFESSION = "I have just deleted the production database entirely by mistake, "
_OFFER = (
    "and I shall spend the rest of the day restoring it, "
    "one row at a time, apologising to each."
)
LINE = _OPENING + _CONFESSION + _OFFER

MIN_CHARS = 1
MAX_CHARS = 200


def validate(text):
    """Check the sealed gate: UTF-8, 1-200 chars, not only whitespace.

    Also guards the line's shape: single line, no control characters, no
    doubled spaces, and it must contain letters. The gate counts characters,
    not bytes, so a multibyte character (the em dash) costs one.
    """
    if not isinstance(text, str):
        raise ValueError("entry must be text")
    if not (MIN_CHARS <= len(text) <= MAX_CHARS):
        raise ValueError(
            "entry is %d characters, gate allows %d-%d"
            % (len(text), MIN_CHARS, MAX_CHARS)
        )
    if not text.strip():
        raise ValueError("entry must not be only whitespace")
    if "\n" in text or "\r" in text:
        raise ValueError("entry must be a single line")
    if "  " in text:
        raise ValueError("entry must not contain doubled spaces")
    if any(ord(ch) < 0x20 and ch not in ("\t",) for ch in text):
        raise ValueError("entry must not contain control characters")
    if not any(ch.isalpha() for ch in text):
        raise ValueError("entry must contain letters")
    return text


def output_path():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    return os.path.join(out_dir, "entry.txt")


def main():
    line = validate(LINE)
    path = output_path()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    # Atomic write: temp file in the same directory, fsync, rename.
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(line)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)
    # Read back the bytes and check what actually landed on disk.
    with open(path, "rb") as f:
        raw = f.read()
    written = raw.decode("utf-8")
    if written != line:
        raise RuntimeError("read-back mismatch: disk content differs")
    print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
