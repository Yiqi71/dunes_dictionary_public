#!/usr/bin/env python3
"""Build the public site's font manifest and content-addressed WOFF2 subsets."""
import fcntl
import hashlib
import html
import io
import json
import re
import unicodedata
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from tempfile import NamedTemporaryFile

from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
FONTS = ROOT / "assets/fonts"
OUTPUT = FONTS / "subsets"
FACES = {
    "logo": ("Chilldin/ChillDINGothic_Regular.otf", "logo", 400),
    "medium": ("Chilldin/ChillDINGothic_Medium.otf", "chill", 575),
    "condensed": ("Chilldin/ChillDINGothic_ConRegular.otf", "condensed", 400),
    "condensed-bold": ("Chilldin/ChillDINGothic_ConSemiBold.otf", "condensed", 600),
    "preview-label": ("Barlow_Condensed/BarlowCondensed-SemiBold.ttf", "preview-label", 600),
    "stint": ("Stint_Ultra_Condensed/StintUltraCondensed-Regular.ttf", "stint", 400),
    **{
        f"barlow-{weight}": (
            f"Barlow_Condensed/BarlowCondensed-{style}.ttf", "barlow", weight
        )
        for weight, style in [(300, "Light"), (400, "Regular"), (500, "Medium"), (600, "SemiBold")]
    },
}
TABS = "词条回声关于日志 ENTRY ECHOES ABOUT DEVLOG"
PREVIEW = "出处提出者回声 Source Proponent Echoes"
ENTRY_FIELDS = (
    "term", "termOri", "sm_title", "brief_definition", "extended_definition",
    "example_sentence", "proposers", "source", "related_works", "diagrams",
    "contributors", "editors",
)
ECHO_FIELDS = ("term", "termOri", "commentAbs", "comments", "contributors", "editors")
ASCII = "".join(chr(code) for code in range(32, 127))


def display_text(value, lang):
    if isinstance(value, str):
        return html.unescape(re.sub(r"<[^>]*>", "", value))
    if isinstance(value, list):
        return "".join(display_text(item, lang) for item in value)
    if isinstance(value, dict):
        if "zh" in value or "en" in value:
            return "".join(display_text(value.get(key), lang) for key in (lang, "ori"))
        return "".join(
            display_text(item, lang) for key, item in value.items()
            if key not in {"src", "image", "images"} or isinstance(item, (list, dict))
        )
    return ""


def code_copy(source):
    code = (ROOT / "assets/js" / source).read_text()
    code = re.sub(r"\\u([0-9a-fA-F]{4})", lambda m: chr(int(m[1], 16)), code)
    return "".join(c for c in html.unescape(code) if ord(c) >= 128)


def write_atomic(path, data):
    with NamedTemporaryFile(dir=path.parent, delete=False) as temporary:
        temporary.write(data)
    temporary_path = Path(temporary.name)
    temporary_path.chmod(0o644)
    temporary_path.replace(path)


def write_font(key):
    face, points = key
    path, family, weight = FACES[face]
    options = subset.Options()
    options.flavor = "woff2"
    options.recalc_timestamp = False
    font = subset.load_font(FONTS / path, options)
    cutter = subset.Subsetter(options=options)
    cutter.populate(unicodes=points)
    cutter.subset(font)
    buffer = io.BytesIO()
    subset.save_font(font, buffer, options)
    data = buffer.getvalue()
    filename = f"{face}-{hashlib.sha256(data).hexdigest()[:16]}.woff2"
    write_atomic(OUTPUT / filename, data)
    return [filename, family, weight]


def build():
    dictionary = json.loads((ROOT / "content/data.json").read_text())
    words = dictionary["words"]
    logs = json.loads((ROOT / "content/devlog.json").read_text())
    groups = {}

    def add(group, **faces):
        groups[group] = {}
        for face, text in faces.items():
            # NFC matches the display pipeline. Include decomposed forms for existing content.
            text = text + unicodedata.normalize("NFC", text) + unicodedata.normalize("NFD", text)
            points = tuple(sorted(set(map(ord, text)).intersection(coverage[face])))
            if points:
                groups[group][face] = (face, points)

    coverage = {}
    for face, (path, _, _) in FACES.items():
        with TTFont(FONTS / path, lazy=True) as font:
            coverage[face] = set(font.getBestCmap())

    originals = "".join(display_text(w.get("termOri"), "en") for w in words)
    titles = {lang: "".join(display_text(w["term"], lang) for w in words) for lang in ("en", "zh")}
    presenter_names = "".join(
        display_text(w["proposers"][0].get("name"), lang)
        for w in words if w.get("proposers") for lang in ("zh", "en")
    )
    add("shell", logo="沙丘词典", medium=TABS)
    add("world-shared", stint=ASCII + titles["en"] + originals + presenter_names,
        **{"barlow-400": ASCII + originals, "barlow-500": "About Now0123456789.",
           "barlow-600": "Dunes Dictionary0123456789" + TABS + titles["en"]})
    add("preview-labels", **{"preview-label": PREVIEW})
    add("world-zh", medium=titles["zh"] + PREVIEW + "未知单词")
    add("search", medium=titles["en"] + titles["zh"] + "未知单词Unknown Term",
        **{"barlow-400": "".join(chr(code) for code in coverage["barlow-400"])})
    detail_ui = ASCII + code_copy("detail.js")
    about_ui = ASCII + code_copy("aboutPanel.js")
    add("panel-shared", medium=ASCII + TABS,
        **{f"barlow-{w}": "".join(chr(code) for code in coverage[f"barlow-{w}"]) for w in (300, 400, 500, 600)})

    for lang in ("zh", "en"):
        add(f"about-{lang}", **{"condensed": about_ui, "condensed-bold": about_ui})
        log_copy = ASCII + display_text(logs, lang) + "开发日志日志"
        add(f"devlog-{lang}", **{"condensed": log_copy, "condensed-bold": log_copy})
        for word in words:
            word_id = word["id"]
            name = word["proposers"][0].get("name") if word.get("proposers") else ""
            preview = display_text(name, lang) + display_text(word.get("commentAbs"), lang) + PREVIEW
            add(f"preview-{lang}-{word_id}", **{"condensed-bold": preview, "barlow-500": ASCII + preview})
            for area, fields in (("entry", ENTRY_FIELDS), ("echoes", ECHO_FIELDS)):
                copy = "".join(display_text(word.get(field), lang) for field in fields) + detail_ui + TABS
                add(f"{area}-{lang}-{word_id}", **{"condensed": copy, "condensed-bold": copy})

    OUTPUT.mkdir(exist_ok=True)

    keys = sorted({key for faces in groups.values() for key in faces.values()})
    with ProcessPoolExecutor(max_workers=4) as pool:
        outputs = dict(zip(keys, pool.map(write_font, keys)))
    manifest = {group: [outputs[key] for key in faces.values()] for group, faces in groups.items()}
    write_atomic(OUTPUT / "manifest.json", (json.dumps(manifest, ensure_ascii=False, separators=(",", ":")) + "\n").encode())
    active = {result[0] for result in outputs.values()}
    for old in OUTPUT.glob("*.woff2"):
        if old.name not in active:
            old.unlink()
    print(f"{len(groups)} groups, {len(active)} font files")


if __name__ == "__main__":
    lock_path = OUTPUT.parent / ".font-subsets.lock"
    with lock_path.open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        build()
