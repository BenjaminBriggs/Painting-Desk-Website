"""Builds data/paints.json, the catalogue the landing page's colour tool matches against.

Reads the app's bundled catalogue (../Plinth/PaintingDeskKit/Sources/PaintingDeskPaintData/Catalogue) and keeps the paints a
ramp or harmony may answer with: the solid finishes (Finish.matchClass == "solid"). Leaves out everything the site
must not show (SPEC.md §4): Citadel, licensed ranges, and names that are someone else's mark or worse. Leaves out
what is no answer to a ramp whatever its finish says: washes, inks, glazes, varnishes, mediums, primers and effects, and
paints whose hex is known to be wrong.
The dataset is MIT-licensed, so its notice is published beside the file (data/LICENSE.txt) and named in it.
Pot shape and cap colour per range follow ../Plinth/PaintingDesk/Components/Paint/PotShape.swift.

    python3 tools/paints.py
"""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CATALOGUE = ROOT.parent / "Plinth/PaintingDeskKit/Sources/PaintingDeskPaintData/Catalogue"
OUT = ROOT / "data/paints.json"

SOLID = {"matte", "satin", "gloss", "fluorescent"}
LEFT_OUT_BRANDS = {"Citadel"}
# Licensed; a data bug (DESIGN.md); mediums and primers; washes
LEFT_OUT_RANGES = re.compile(r"D&D|Fluor Metallic|Auxiliary|Surface|Warpaints Tone")
LEFT_OUT_NAMES = re.compile(r"\bultramar\b|\bork\b|\bSS\b|waffen|\bchink\b", re.I)
# Not a colour to paint a step with. "Medium" and "Primer" alone are also shades (Red Medium, Track Primer, Red Primer
# Base), so those two are matched by the whole product name.
LEFT_OUT_KINDS = re.compile(
    r"\b(wash|washable|ink|glaze|varnish|stains|texture)\b|\b(mixing|matte?|gloss) medium\b|^matt (black|grey|white) primer$|^metallics:",
    re.I,
)

WHITE, BLACK, RED, GREEN, TEAL, CRIMSON, BLUE = "FFFFFF", "2C2A29", "A8322C", "3F6B3A", "2A9099", "C9264A", "2F5C8A"


def shape(brand, rng):
    rng = rng.lower()
    if brand == "The Army Painter" or brand == "P3":
        return "armypainter"
    if brand == "AK Interactive":
        if "artist" in rng:
            return "tube"
        if any(word in rng for word in ("primer", "varnish", "auxiliary")):
            return "pot"
        return "ak"
    if brand == "Scale75":
        if rng.startswith("artist"):
            return "tube"
        if rng.startswith(("soil works", "primer")):
            return "pot"
        return "s75"
    if brand == "Liquitex":
        return "liquitex" if "ink" in rng else "tube"
    if brand == "Green Stuff World":
        return "pot" if "surface" in rng else "generic"
    if brand == "Tamiya":
        return "pot"
    return "generic"


def cap(brand, rng):
    rng = rng.lower()
    if brand == "The Army Painter":
        # "tone" as a word: Warpaints Tone is a wash, the Skin Tones set is not.
        if "wash" in rng or "quickshade" in rng or re.search(r"\btone\b", rng):
            return RED
        if "metallic" in rng or "primer" in rng:
            return BLACK
        if "effects" in rng:
            return GREEN
        return WHITE
    if brand == "AK Interactive":
        if "ink" in rng or "wash" in rng:
            return TEAL
        if "quick" in rng:
            return CRIMSON
        if any(word in rng for word in ("varnish", "auxiliary", "primer", "artist")):
            return BLACK
        return WHITE
    if brand == "Vallejo":
        return BLACK if rng.startswith(("xpress", "game", "squidmar")) else WHITE
    if brand == "Scale75":
        return BLUE if rng.startswith("fantasy") else BLACK
    if brand == "P3":
        return WHITE
    return BLACK


def answers_a_step(paint):
    """Whether the colour tool may offer this paint."""
    brand, name = paint["brand"], paint["name"]
    if paint["finish"] not in SOLID or brand in LEFT_OUT_BRANDS or paint.get("hexTrusted") is False:
        return False
    return not (LEFT_OUT_RANGES.search(paint["range"]) or LEFT_OUT_NAMES.search(name) or LEFT_OUT_KINDS.search(name))


def main():
    ranges, index, paints = [], {}, []
    for path in sorted(CATALOGUE.glob("*.json")):
        for paint in json.loads(path.read_text())["paints"]:
            if not answers_a_step(paint):
                continue
            brand, rng, name = paint["brand"], paint["range"], paint["name"]
            key = (brand, rng)
            if key not in index:
                index[key] = len(ranges)
                ranges.append([brand, rng, shape(brand, rng), cap(brand, rng)])
            paints.append([index[key], name, paint["hex"].lstrip("#").upper()])
    # By name, as ColourEngine.nearest breaks a tie: hundreds of paints share a hex, and the tool takes the first.
    paints.sort(key=lambda paint: paint[1])
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps({"licence": "/data/LICENSE.txt", "ranges": ranges, "paints": paints}, ensure_ascii=False, separators=(",", ":")))
    print(f"{len(paints)} paints in {len(ranges)} ranges from {len({r[0] for r in ranges})} brands -> {OUT}")


if __name__ == "__main__":
    main()
