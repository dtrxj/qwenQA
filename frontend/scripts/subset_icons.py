"""From frontend, run: uv run --no-project --with "fonttools[woff]" python scripts/subset_icons.py."""

import re
from pathlib import Path
from shutil import copyfile

from fontTools import subset
from fontTools.ttLib import TTFont


root = Path(__file__).resolve().parents[1]
original = root / "node_modules/material-symbols"
icons = set()
for page in (root / "src").rglob("*.vue"):
    source = page.read_text(encoding="utf-8")
    for label in re.findall(r'<span\b[^>]*\bmaterial-symbols-outlined\b[^>]*>(.*?)</span>', source, re.DOTALL):
        label = label.strip()
        icons.update(re.findall(r"'([a-z0-9_]+)'", label) if label.startswith("{{") else [label])

font = TTFont(original / "material-symbols-outlined.woff2", recalcTimestamp=False)
glyph_names = set(font.getGlyphOrder())
missing = icons - glyph_names
if missing:
    raise SystemExit(f"Missing icon glyphs: {', '.join(sorted(missing))}")

options = subset.Options()
options.layout_closure = False
subsetter = subset.Subsetter(options=options)
subsetter.populate(glyphs=icons, text="".join(sorted(set("".join(icons)))))
subsetter.subset(font)
font.save(root / "src/material-symbols-subset.woff2")
(root / "public").mkdir(exist_ok=True)
copyfile(original / "LICENSE", root / "public/material-symbols-LICENSE.txt")
print(f"Included {len(icons)} Material Symbols.")
