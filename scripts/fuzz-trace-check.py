#!/usr/bin/env python3
"""Does trace-check.py notice every edit that matters, and no other, on projects it has never seen?

random_projects.py writes small projects in the many ways people write requirements, criteria,
citations and index tables. For each one this script records the lock, then changes single words
that something built rests on (the check must fail) and makes edits that change no wording:
reflowing, other list markers, wider tables, a new status or owner (it must stay quiet).

Usage:  python3 scripts/fuzz-trace-check.py [FIRST-SEED COUNT]     (default: 0 80, about 40 s on 4 cores)
Exit:   0 = nothing went wrong, 1 = the edits listed were missed or reported for nothing.
"""
import contextlib
import io
import multiprocessing
import random
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import random_projects  # noqa: E402

SCRIPT = Path(__file__).resolve().parent / "trace-check.py"
CODE = compile(SCRIPT.read_text(encoding="utf-8"), str(SCRIPT), "exec")
WORDS = 25  # words changed per project; at least one of every kind of place


def check(root, *args):
    out, argv = io.TextIOWrapper(io.BytesIO(), encoding="utf-8"), sys.argv
    sys.argv = [str(SCRIPT), str(root), *args]
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            exec(CODE, {"__name__": "__main__", "__file__": str(SCRIPT)})
    except SystemExit as stop:
        code = stop.code or 0
    finally:
        sys.argv = argv
    out.flush()
    return code, [line.strip() for line in out.buffer.getvalue().decode("utf-8").splitlines() if "FAIL" in line]


def write(root, files):
    for name, text in files.items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_bytes(text.encode("utf-8"))


def one_project(seed):
    """(edits tried, what went wrong)."""
    files, words, _ = random_projects.render(seed)
    tried, wrong = 1, []
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        write(root, files)
        check(root, "--accept")
        code, said = check(root)
        if code:
            return 1, [f"seed {seed}: fails before any edit: {said[0]}"]
        choice = random.Random(seed)
        by_place = {}
        matter = [w for w in words if w[2] == "must"]
        for word in choice.sample(matter, len(matter)):
            by_place.setdefault(word[1], word)
        rest = [w for w in matter if by_place[w[1]] is not w]
        for word, place, _ in list(by_place.values()) + choice.sample(rest, max(0, min(len(rest), WORDS - len(by_place)))):
            write(root, {name: text.replace(word, "altered") for name, text in files.items()})
            tried += 1
            if check(root)[0] != 1:
                wrong.append(f"seed {seed}: MISSED '{word}' changed in {place}")
        for knob, values in random_projects.KNOB_ALTS.items():
            for value in values:
                other = random_projects.render(seed, {knob: value})[0]
                if other != files:
                    write(root, other)
                    tried += 1
                    code, said = check(root)
                    if code:
                        wrong.append(f"seed {seed}: FALSE ALARM on {knob}={value}: {said[0]}")
    return tried, wrong


def main():
    first, count = (int(a) for a in sys.argv[1:3]) if len(sys.argv) > 2 else (0, 80)
    with multiprocessing.Pool() as pool:
        results = pool.map(one_project, range(first, first + count), chunksize=1)
    wrong = [w for _, ws in results for w in ws]
    for line in wrong:
        print(f"  {line}")
    print(f"{count} projects, {sum(n for n, _ in results)} runs, {len(wrong)} went wrong")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
