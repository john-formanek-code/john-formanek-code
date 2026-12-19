"""Run python3 tools/check_profile.py before publishing profile artwork.

Requires Python 3.9+. Reads the local README and assets only. Comparing the
icon group allows the card layout and typography to vary by theme and width.
"""

import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SVG = "{http://www.w3.org/2000/svg}"
VARIANTS = ("light", "dark", "light-mobile", "dark-mobile")


def check(root):
    readme = (root / "README.md").read_text(encoding="utf-8")
    names = re.findall(r'\b(?:src|srcset)="\./assets/([\w.-]+\.svg)"', readme)
    cards = {}
    errors = []
    if not names:
        errors.append("No local SVG references found in README.md")

    for name in sorted(set(names)):
        try:
            svg = ET.parse(root / "assets" / name).getroot()
        except (OSError, ET.ParseError) as error:
            errors.append(f"{name} — {error}")
            continue
        if svg.tag != SVG + "svg" or not svg.get("viewBox"):
            errors.append(f"{name} — expected an SVG with a viewBox")

        if not name.startswith("link-"):
            continue
        match = re.fullmatch(r"link-(.+)-((?:dark|light)(?:-mobile)?)\.svg", name)
        if not match:
            errors.append(f"{name} — unrecognized card variant")
            continue
        brand, variant = match.groups()
        icon = svg.find(f".//{SVG}g[@clip-path='url(#icon)']")
        if icon is None or not len(icon):
            errors.append(f"{name} — missing logo artwork")
            continue
        cards.setdefault(brand, {})[variant] = ET.canonicalize(
            ET.tostring(icon, encoding="unicode"), strip_text=True
        )

    if not cards:
        errors.append("No venture cards found in README.md")
    for brand, variants in cards.items():
        for variant in VARIANTS:
            name = f"link-{brand}-{variant}.svg"
            if names.count(name) != 1:
                errors.append(f"{name} — expected exactly one README reference")
            elif variant in variants and "light" in variants:
                if variants[variant] != variants["light"]:
                    errors.append(f"{name} — logo differs from link-{brand}-light.svg")

    if errors:
        raise ValueError("\n".join(errors))
    return len(set(names)), len(cards)


if __name__ == "__main__":
    try:
        images, brands = check(ROOT)
    except (ValueError, OSError) as exc:
        sys.exit(str(exc))
    print(f"Checked {images} SVGs and four logo variants for each of {brands} ventures.")
