"""Round-1 gate for the Part II drafts in design/drafts/textbook/ (chapters 12-18).

The drafts are not under docs/ yet, so tests/test_textbook.py and tests/test_docs_integrity.py
cannot see them. This script applies the same page rules (imported from those modules, not
copied), the Part II caption-number rule, and a mirror of the 1D deep-link grammar and static
catalogue of design/plans/2026-09-26-contracts.md. In round 2 the drafts move into docs/textbook/
and tests/test_textbook.py checks them against the real quviz.lab1d catalogue instead.

    uv run --locked --no-sync python -B design/review-kit/m2/check_drafts.py --all            # all seven required
    uv run --locked --no-sync python -B design/review-kit/m2/check_drafts.py 12-grid-infinite-well.md

Prints one OK line (with the caption literals) per clean draft; exits 1 on any problem.
"""

import argparse
import re
import sys
from functools import cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DRAFTS = ROOT / "design" / "drafts" / "textbook"
TEXTBOOK = ROOT / "docs" / "textbook"
PLAN = ROOT / "design" / "plans" / "2026-09-26-part-e-textbook.md"
sys.path.insert(0, str(ROOT / "tests"))

from test_docs_integrity import (  # noqa: E402
    INLINE_MATH,
    TABLE_ROW,
    control_byte_violations,
    corpus_orphan_patterns,
    orphan_fragment_violations,
)
from test_textbook import (  # noqa: E402
    DEVELOPER_JARGON,
    HTML_TAG_LOOKALIKE,
    LEARNER_TAIL,
    QUESTION,
    _integer,
    _level_two_ids,
    figures_in,
)

TAIL = list(LEARNER_TAIL)
CHAPTERS = {
    "12-grid-infinite-well.md": (
        "# 第 12 章 网格上的薛定谔方程：无限深势阱",
        ["goals", "one-dimension", "grid-matrix", "nodes", "sign-convention", "discrete-spectrum", "convergence", *TAIL],
        [
            "mode=lab1d&exp=infinite-well&width=2&dx=0.015625&level=0&view=levels&ov=ref",
            "mode=lab1d&exp=infinite-well&width=2&dx=0.25&level=6&view=state&ov=ref",
            "mode=lab1d&exp=infinite-well&width=2&dx=0.03125&level=0&view=convergence",
        ],
    ),
    "13-harmonic-oscillator.md": (
        "# 第 13 章 谐振子：网格误差与盒子误差",
        ["goals", "oscillator-levels", "turning-points", "computational-box", "grid-error", "error-budget", *TAIL],
        [
            "mode=lab1d&exp=harmonic-oscillator&omega=1&box=10&dx=0.02&level=0&view=levels&ov=ref,turning",
            "mode=lab1d&exp=harmonic-oscillator&omega=1&box=10&dx=0.02&level=0&view=state&ov=ref,forbidden",
            "mode=lab1d&exp=harmonic-oscillator&omega=1&box=3&dx=0.02&level=5&view=levels&ov=ref",
            "mode=lab1d&exp=harmonic-oscillator&omega=1&box=10&dx=0.02&level=11&view=convergence",
            "mode=lab1d&exp=harmonic-oscillator&omega=1&box=3&dx=0.4&level=3&view=budget",
        ],
    ),
    "14-finite-well.md": (
        "# 第 14 章 有限深势阱：禁区、盒态与跳变势",
        ["goals", "lower-the-walls", "counting-bound-states", "forbidden-region", "box-states", "near-threshold",
         "discontinuous-potential", *TAIL],
        [
            "mode=lab1d&exp=finite-well&depth=10&halfwidth=1&box=8&dx=0.005&level=2&view=levels&ov=ref,forbidden",
            "mode=lab1d&exp=finite-well&depth=0.5&halfwidth=1&box=32&dx=0.005&level=0&view=state&ov=ref,forbidden",
            "mode=lab1d&exp=finite-well&depth=20&halfwidth=1&box=8&dx=0.005&level=4&view=levels&ov=ref",
            "mode=lab1d&exp=finite-well&depth=10&halfwidth=1&box=8&dx=0.005&level=0&view=convergence&ov=point",
        ],
    ),
    "15-wave-packets.md": (
        "# 第 15 章 从定态到波包：拍频与 Crank–Nicolson",
        ["goals", "stationary-phase", "beats", "wave-packets", "crank-nicolson", "free-packet", "diagnostics",
         "dispersion", "coherent-state", *TAIL],
        [
            "mode=lab1d&exp=well-superposition&states=1-2&view=observable",
            "mode=lab1d&exp=free-packet&k=2&dx=0.05&frame=120&view=density&ov=ref,mean",
            "mode=lab1d&exp=free-packet&k=2&dx=0.05&frame=120&view=diagnostics",
            "mode=lab1d&exp=free-packet&k=4&dx=0.2&frame=80&view=density&ov=ref,mean",
            "mode=lab1d&exp=coherent-state&x0=3&scheme=crank-nicolson&substeps=10&view=observable",
        ],
    ),
    "16-double-well.md": (
        "# 第 16 章 双势阱：隧穿就是拍频",
        ["goals", "doublets", "splitting", "tunnelling-beat", "two-computations", "slow-not-absent", "hybrid-analogy",
         "energy-reference", *TAIL],
        [
            "mode=lab1d&exp=double-well&depth=10&sep=0.5&level=1&view=levels&ov=ref",
            "mode=lab1d&exp=double-well-tunnelling&sep=0.5&frame=28&view=density&ov=mean",
            "mode=lab1d&exp=double-well-tunnelling&sep=0.5&view=observable",
            "mode=lab1d&exp=double-well-tunnelling&sep=1.5&frame=120&view=density&ov=mean",
        ],
    ),
    "17-barrier-scattering.md": (
        "# 第 17 章 势垒散射：隧穿与动量平均",
        ["goals", "plane-wave-transmission", "packet-transmission", "momentum-average", "two-measurements",
         "over-barrier", "interference", "scattering-completion", *TAIL],
        [
            "mode=lab1d&exp=barrier&height=1&energy=0.5&width=1&frame=120&view=density&ov=mean",
            "mode=lab1d&exp=barrier&height=1&energy=0.5&width=2&view=observable",
            "mode=lab1d&exp=barrier&height=1&energy=2&width=1&frame=120&view=density&ov=mean",
            "mode=lab1d&exp=barrier&height=1&energy=0.5&width=1&frame=60&view=density",
        ],
    ),
    "18-periodic-split-operator.md": (
        "# 第 18 章 周期边界与分裂算符：怎样判断结果可信",
        ["goals", "ring", "degenerate-basis", "split-operator", "walls-and-wrap", "conservation-vs-accuracy",
         "checklist", "next", *TAIL],
        [
            "mode=lab1d&exp=ring&basis=complex&level=1&view=levels",
            "mode=lab1d&exp=free-packet&k=4&dx=0.05&frame=120&view=density&ov=ref",
            "mode=lab1d&exp=ring-packet&k=4&frame=120&view=density&ov=ref",
            "mode=lab1d&exp=coherent-state&x0=3&scheme=crank-nicolson&substeps=1&view=observable",
            "mode=lab1d&exp=coherent-state&x0=3&scheme=split-operator&substeps=1&view=diagnostics",
        ],
    ),
}

# Mirror of the contract catalogue: parameters (catalogue order, static values), kind, views, overlays.
STATIONARY_VIEWS = ("levels", "state", "convergence", "budget")
STATIONARY_OVERLAYS = ("ref", "grid", "turning", "forbidden")
EVOLUTION_VIEWS = ("density", "observable", "diagnostics")
CATALOGUE = {
    "infinite-well": ("stationary", {"width": ["2"], "dx": ["0.25", "0.125", "0.0625", "0.03125", "0.015625"]},
                      ("levels", "state", "convergence"), ("ref", "grid")),
    "harmonic-oscillator": ("stationary", {"omega": ["1"], "box": ["3", "10"], "dx": ["0.4", "0.1", "0.02"]},
                            STATIONARY_VIEWS, STATIONARY_OVERLAYS),
    "finite-well": ("stationary", {"depth": ["0.5", "10", "20"], "halfwidth": ["1"], "box": ["8", "32"], "dx": ["0.005"]},
                    STATIONARY_VIEWS, (*STATIONARY_OVERLAYS, "point")),
    "double-well": ("stationary", {"depth": ["10"], "sep": ["0.5", "1", "1.5"]}, STATIONARY_VIEWS, STATIONARY_OVERLAYS),
    "ring": ("stationary", {"basis": ["complex", "real"]}, ("levels", "state"), ("ref", "grid")),
    "well-superposition": ("evolution", {"states": ["1", "1-2", "1-3"]}, EVOLUTION_VIEWS, ("re", "im", "ref", "mean")),
    "free-packet": ("evolution", {"k": ["2", "4"], "dx": ["0.2", "0.1", "0.05"]}, EVOLUTION_VIEWS, ("re", "im", "ref", "mean")),
    "ring-packet": ("evolution", {"k": ["2", "4"]}, EVOLUTION_VIEWS, ("re", "im", "ref", "mean")),
    "coherent-state": ("evolution", {"x0": ["3"], "scheme": ["crank-nicolson", "split-operator"], "substeps": ["1", "10"]},
                       EVOLUTION_VIEWS, ("re", "im", "ref", "mean")),
    "barrier": ("evolution", {"height": ["1"], "energy": ["0.5", "1", "2"], "width": ["0.5", "1", "2"]},
                EVOLUTION_VIEWS, ("re", "im", "mean")),
    "double-well-tunnelling": ("evolution", {"sep": ["0.5", "1", "1.5"]}, EVOLUTION_VIEWS, ("re", "im", "mean")),
}
FINITE_WELL_BOUND = {"0.5": 1, "10": 3, "20": 5}  # ceil(2 z0 / pi), z0 = sqrt(2 V0) for half-width 1

ALLOWED_CITATIONS = {
    "[@griffiths2018qm, ch. 2 (pp. 25--90)]",
    "[@griffiths2018qm, ch. 4 (pp. 131--197)]",
    "[@griffiths2018qm, problem 4.49, eqs. (4.220)--(4.221), pp. 187--188]",
    "[@crank1947]",
    "[@feit1982-spectral]",
}
MINUS = "\N{MINUS SIGN}"
CAPTION_PREFIX = re.compile(r"^\*\*图 (?P<label>\d+\.\d+)\*\*")
CAPTION_MATH = re.compile(r"\$(?P<body>[^$]+)\$")
MATH_SCRIPT = re.compile(r"[_^](?:\{[^{}]*\}|\\[A-Za-z]+|.)")
CROSS_REFERENCE = re.compile(r"第 \d+ 章|图 \d+\.\d+")
NUMBER_LITERAL = re.compile(rf"(?<![0-9A-Za-z.])[{MINUS}+-]?[0-9]+(?:[.][0-9]+)?(?:e[{MINUS}+-]?[0-9]+)?(?: ?%)?")
LINK = re.compile(r"\]\((?P<target>[^)\s]+)\)")
CITATION = re.compile(r"(?<!\\)\[@[^\]]+\]")


def level_count(exp, values):
    if exp == "infinite-well":
        return min(8, round(float(values["width"]) / float(values["dx"])) - 1)
    if exp == "finite-well":
        points = round(2 * float(values["box"]) / float(values["dx"])) - 1
        return min(points, FINITE_WELL_BOUND[values["depth"]] + 3)
    return {"harmonic-oscillator": 12, "double-well": 4, "ring": 7}[exp]


def deep_link_problems(link):
    pairs = [part.partition("=") for part in link.split("&")]
    if any(not sep or not key or not value for key, sep, value in pairs):
        return [f"malformed deep link {link!r}"]
    keys = [key for key, _, _ in pairs]
    state = {key: value.replace("%2C", ",") if key == "ov" else value for key, _, value in pairs}
    if len(state) != len(keys) or state.get("mode") != "lab1d" or state.get("exp") not in CATALOGUE:
        return [f"{link!r}: duplicate keys, mode other than lab1d or unknown exp"]
    kind, parameters, views, overlays = CATALOGUE[state["exp"]]
    order = ["embed", "mode", "exp", *parameters, "level", "frame", "view", "ov"]
    if any(key not in order for key in keys) or keys != sorted(keys, key=order.index) or "embed" in keys:
        return [f"{link!r}: keys must be a subset of {order}, in that order, without embed"]
    problems = [f"{link!r}: {name} must be one of {values}" for name, values in parameters.items()
                if state.get(name) not in values]
    if problems:
        return problems
    if kind == "stationary":
        level = _integer(state.get("level", ""))
        if ("frame" in state or level is None or str(level) != state["level"]
                or not 0 <= level < level_count(state["exp"], state)):
            problems.append(f"{link!r}: a stationary figure spells an exported level and no frame")
    elif "level" in state or ("frame" in state and _integer(state["frame"]) not in range(1, 121)):
        problems.append(f"{link!r}: an evolution figure spells frame=1..120 (or none for 0) and no level")
    if state.get("view") not in views:
        problems.append(f"{link!r}: view must be one of {views}")
    chosen = state["ov"].split(",") if "ov" in state else []
    if any(o not in overlays for o in chosen) or chosen != sorted(set(chosen), key=overlays.index):
        problems.append(f"{link!r}: ov must list overlays from {overlays} once, in that order")
    return problems


def caption_problems(label, caption):
    problems = []
    if not caption.startswith(f"**图 {label}**"):
        problems.append(f"caption must start with **图 {label}**")
    for span in CAPTION_MATH.finditer(caption):
        if re.search(r"[0-9]", MATH_SCRIPT.sub("", span.group("body"))):
            problems.append(f"图 {label}: digits in caption math {span.group(0)!r}; write numbers in plain text")
    text = CROSS_REFERENCE.sub("", CAPTION_MATH.sub("", CAPTION_PREFIX.sub("", caption)))
    return problems, NUMBER_LITERAL.findall(text)


def anchors_of(path):
    return set(re.findall(r"\{#([a-z0-9-]+)\}", path.read_text(encoding="utf-8")))


def link_problems(text, path):
    problems = []
    for match in LINK.finditer(text):
        target = match.group("target")
        page, _, anchor = target.partition("#")
        candidates = [(TEXTBOOK / page), (DRAFTS / page)] if page else [path]
        found = next((candidate for candidate in candidates if candidate.is_file()), None)
        if found is None:
            problems.append(f"link target {target!r} does not exist")
        elif anchor and found.suffix == ".md" and anchor not in anchors_of(found):
            problems.append(f"link anchor {target!r} does not exist")
    return problems


@cache
def chapter_task(number):
    # Use the editorial brief directly so verbatim captions and exercise titles
    # have one source. Only the E0 chapter tasks contain these figure blocks.
    plan = PLAN.read_text(encoding="utf-8")
    heading = f"### Task E0.{number - 9}: Chapter {number} draft"
    return plan.split(heading, 1)[1].split("\n### Task ", 1)[0]


def editorial_problems(text, task):
    problems = []
    headings = re.findall(r"^  - \x60(## [^\x60\n]+\{#[\w-]+\})\x60", task, re.M)
    if re.findall(r"^## .+$", text, re.M) != headings:
        problems.append("section headings differ from the E0 chapter brief")
    required_links = set(re.findall(r"\]\(([^()\s]+\.md(?:#[\w-]+)?)\)", task))
    for missing in sorted(required_links - set(LINK.findall(text))):
        problems.append(f"missing chapter cross-reference {missing!r}")
    expected_blocks = re.findall(r'^<figure [^\n]*\n[^\n]+\n</figure>$', task, re.M)
    # The query can also spell its overlay delimiter as a percent-encoded comma.
    blocks = re.findall(r'(?<=\n\n)<figure [^\n]*\n[^\n]+\n</figure>(?=\n\n)', text)
    if [b.replace("%2C", ",") for b in blocks] != expected_blocks:
        problems.append("figure markup or caption differs from the E0 chapter brief")
    if text.count("<figure") != len(blocks) or text.count("</figure>") != len(blocks):
        problems.append("unmatched figure tags or missing blank lines around a figure")
    titles = re.findall(r' {4}- \x60((?:!!! warning|\?\?\? question) "[^"\n]+")\x60', task)
    actual = re.findall(r'^(?:!!! warning|\?\?\? question) "[^"\n]+"$', text, re.M)
    if actual != titles:
        problems.append("misconceptions or exercises differ from the E0 chapter brief")
    for title in actual:
        body = text.split(title + "\n", 1)[1].lstrip("\n")
        if not body.startswith("    "):
            problems.append(f"missing indented explanation or answer after {title}")
    prose_pins = re.search(r"\*\*Prose literals \(write exactly\):\*\* ([^\n]+)", task)
    prose = re.sub(r"<figure\b.*?</figure>", "", text, flags=re.S)
    if prose_pins:
        for literal in re.findall(r"\x60([^\x60]+)\x60", prose_pins[1]):
            if literal not in prose:
                problems.append(f"missing required body literal {literal!r}")
    return problems


def check(name):
    h1, sections, links = CHAPTERS[name]
    path = DRAFTS / name
    data = path.read_bytes()
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as exc:
        return [f"invalid UTF-8 at byte {exc.start}"], {}, 0, 0
    lines = text.splitlines()
    problems = [f"byte {hit}" for hit in control_byte_violations(data)]
    problems += [f"LaTeX fragment {hit}" for hit in orphan_fragment_violations(data, corpus_orphan_patterns())]
    for number, line in enumerate(lines, 1):
        if TABLE_ROW.match(line) and any("|" in m.group("body") for m in INLINE_MATH.finditer(line.replace("\\|", ""))):
            problems.append(f"line {number}: raw | inside $...$ on a table row; write \\lvert...\\rvert")
        if HTML_TAG_LOOKALIKE.search(line):
            problems.append(f"line {number}: looks like raw HTML (write \\lt for <): {line.strip()[:60]!r}")
        if line.startswith(("???", "!!!")) and ("“" in line or "”" in line):
            problems.append(f"line {number}: typographic quotes in a ???/!!! title")
    if not lines or lines[0] != h1:
        problems.append(f"H1 must be exactly {h1!r}")
    ids, heading_problems = _level_two_ids(name, text)
    problems += heading_problems
    if ids != sections:
        problems.append(f"sections {ids} != {sections}")
    exercises = text.partition("{#exercises}")[2].partition("{#further-reading}")[0]
    if len(QUESTION.findall(exercises)) < 3:
        problems.append("needs at least three ??? question blocks under exercises")
    citations = CITATION.findall(text)
    if not citations:
        problems.append("cites nothing")
    problems += [f"citation {c!r} is not in the allowed list" for c in citations if c not in ALLOWED_CITATIONS]
    if match := DEVELOPER_JARGON.search(text):
        problems.append(f"developer jargon {match.group(0)!r}")
    if "详情面板" in text:
        problems.append("write 详情 tabs by name, never 详情面板")
    if not 120 <= len(lines) <= 240:
        problems.append(f"{len(lines)} lines; a chapter has 120-240")
    figures = figures_in(text)
    if [(attrs.get("data-lab") or "").replace("%2C", ",") for attrs, _ in figures] != links:
        problems.append(f"figures {[attrs.get('data-lab') for attrs, _ in figures]} != {links}")
    literals = {}
    number = name[:2]
    for index, (attrs, caption) in enumerate(figures, 1):
        if "quviz-figure" not in (attrs.get("class") or "").split() or "markdown" not in attrs:
            problems.append(f"figure {index}: needs class quviz-figure and the markdown attribute")
        problems += deep_link_problems(attrs.get("data-lab") or "")
        caption_issues, found = caption_problems(f"{number}.{index}", caption)
        problems += caption_issues
        literals[f"{number}.{index}"] = found
    problems += link_problems(text, path)
    problems += editorial_problems(text, chapter_task(int(number)))
    return problems, literals, len(lines), text.count("【待复核】")


def main(names):
    failed = False
    figures = 0
    for name in names:
        if name not in CHAPTERS or not (DRAFTS / name).is_file():
            print(f"MISSING {name}")
            failed = True
            continue
        problems, literals, count, pending = check(name)
        if problems:
            failed = True
            print(f"FAIL {name}")
            for problem in problems:
                print(f"  - {problem}")
        else:
            print(f"OK {name} ({count} lines, {pending} x 【待复核】)")
            figures += len(literals)
            for label, found in literals.items():
                print(f"  图 {label}: {' '.join(found)}")
    if names and not failed:
        print(f"Checked {len(names)} chapters, {figures} figures.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("chapters", nargs="*", metavar="CHAPTER.md")
    parser.add_argument("--all", action="store_true", help="require all seven registered chapters")
    args = parser.parse_args()
    if args.all and args.chapters:
        parser.error("choose --all or individual chapter names")
    if args.all:
        extras = {path.name for path in DRAFTS.glob("*.md")} - CHAPTERS.keys()
        if extras:
            parser.error(f"unregistered chapters: {sorted(extras)}")
    names = list(CHAPTERS) if args.all else args.chapters or [
        name for name in CHAPTERS if (DRAFTS / name).is_file()
    ]
    sys.exit(main(names))
