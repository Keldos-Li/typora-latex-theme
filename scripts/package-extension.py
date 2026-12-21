"""Build the Typora v2 extension directly from an explicit set of source files."""

import json
import tomllib
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
THEME = SRC / "themes/latex"
PACKAGE = ROOT / "dist/typora-latex.typora-extension"

OUTLINE_ENTRY = "outline/outline.html"
EXTENSION_FILES = ("typora-extension.json", OUTLINE_ENTRY, "outline/outline.css", "outline/outline.js")
FONTS = {f"fonts/paper-roman-{style}.woff2" for style in ("regular", "italic", "bold", "bolditalic")}
FONTS.update(f"fonts/paper-mono-{style}.woff2" for style in ("regular", "italic"))
THEME_FILES = (
    "theme.toml", "theme.css",
    "fonts/GUST-FONT-LICENSE.txt", "fonts/MANIFEST-Paper-Roman.txt",
    "fonts/MANIFEST-Paper-Mono.txt", *sorted(FONTS),
)


def main():
    manifest = json.loads((SRC / "typora-extension.json").read_text(encoding="utf-8"))
    theme = tomllib.loads((THEME / "theme.toml").read_text(encoding="utf-8"))
    if manifest["permissions"] != {"document": "read"}:
        raise ValueError("The outline only needs read access to the document")
    if manifest["contributes"]["themes"] != ["themes/latex"] or theme["css"] != "theme.css":
        raise ValueError("Theme paths do not match the package layout")
    if [view["entry"] for view in manifest["contributes"]["detailViews"]] != [OUTLINE_ENTRY]:
        raise ValueError("Expected the numbered outline view")
    if {font["src"] for font in theme["fonts"]} != FONTS:
        raise ValueError("Bundled fonts do not match theme.toml")

    files = {"LICENSE": ROOT / "LICENSE"}
    for folder, names in ((SRC, EXTENSION_FILES), (THEME, THEME_FILES)):
        for name in names:
            source = folder / name
            files[source.relative_to(SRC).as_posix()] = source
    PACKAGE.parent.mkdir(parents=True, exist_ok=True)
    temporary = PACKAGE.with_suffix(".tmp")
    try:
        with ZipFile(temporary, "w") as archive:
            for name, source in files.items():
                # Fixed timestamps and file modes keep repeated builds identical.
                entry = ZipInfo(name)
                entry.create_system = 3
                entry.external_attr = 0o100644 << 16
                archive.writestr(entry, source.read_bytes(), compress_type=ZIP_DEFLATED)
        temporary.replace(PACKAGE)
    finally:
        temporary.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
