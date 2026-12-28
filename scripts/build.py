"""Assemble local Typora packages and matching store sources from the same files."""

import argparse
import json
import shutil
import tomllib
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
MANIFEST = "typora-extension.json"
THEME_PATH = "themes/latex"
OUTLINE = "outline/outline.html"
FONTS = {f"fonts/paper-roman-{style}.woff2" for style in ("regular", "italic", "bold", "bolditalic")}
FONTS.update(f"fonts/paper-mono-{style}.woff2" for style in ("regular", "italic"))
THEME_FILES = (
    "theme.toml", "theme.css", "fonts/GUST-FONT-LICENSE.txt",
    "fonts/MANIFEST-Paper-Roman.txt", "fonts/MANIFEST-Paper-Mono.txt", *sorted(FONTS),
)
TOOLKIT_FILES = (OUTLINE, "outline/outline.css", "outline/outline.js")
PACKAGES = {
    "theme": ("themes", "latex.typora-theme", THEME_PATH, THEME_FILES),
    "toolkit": ("extensions", "latex-toolkit.typora-extension", "", TOOLKIT_FILES),
}


def manifest(product):
    return json.loads((ROOT / product / MANIFEST).read_text(encoding="utf-8"))


def validate(product, data):
    if product == "theme":
        if data["contributes"] != {"themes": [THEME_PATH]} or any(
            key in data for key in ("permissions", "main", "background", "binaries")
        ):
            raise ValueError("The theme must only contribute themes")
        src = ROOT / "theme/src"
        theme = tomllib.loads((src / "theme.toml").read_text(encoding="utf-8"))
        if theme["css"] != "theme.css" or {font["src"] for font in theme["fonts"]} != FONTS:
            raise ValueError("Bundled files do not match theme.toml")
        # The detail iframe carries the toolkit ID, even when the theme is a separate package.
        selector = f'data-extension="{manifest("toolkit")["id"]}"'
        if selector not in (src / "theme.css").read_text(encoding="utf-8"):
            raise ValueError("The theme must target the current toolkit ID")
    else:
        if data["permissions"] != {"document": "read"}:
            raise ValueError("The outline only needs read access to the document")
        if [v["entry"] for v in data["contributes"]["detailViews"]] != [OUTLINE]:
            raise ValueError("Expected the numbered outline view")


def build(product):
    category, filename, prefix, names = PACKAGES[product]
    source = ROOT / product
    data = manifest(product)
    validate(product, data)
    package_id = data["id"]
    if package_id in ("", ".", "..") or Path(package_id).name != package_id:
        raise ValueError("Expected a package ID, not a path")
    target = DIST / "store" / category / package_id
    target.parent.mkdir(parents=True, exist_ok=True)
    files = {"LICENSE": ROOT / "LICENSE", MANIFEST: source / MANIFEST}
    for name in names:
        files[(Path(prefix) / name).as_posix()] = source / "src" / name
    # A theme's cover is also its preview in Typora's settings.
    cover = source / "assets/cover.webp"
    if product == "theme" and cover.is_file():
        files["cover.webp"] = cover

    with TemporaryDirectory(dir=DIST) as tmp:
        stage = Path(tmp) / package_id
        archive = Path(tmp) / filename
        with ZipFile(archive, "w") as z:
            for name, path in files.items():
                dest = stage / name
                dest.parent.mkdir(parents=True, exist_ok=True)
                content = path.read_bytes()
                dest.write_bytes(content)
                entry = ZipInfo(name)  # Fixed timestamps and modes for repeatable builds.
                entry.create_system = 3
                entry.external_attr = 0o100644 << 16
                z.writestr(entry, content, compress_type=ZIP_DEFLATED)
        shutil.copyfile(source / "README.md", stage / "README.md")
        for name in ("cover.webp", "screenshot.webp"):
            image = source / "assets" / name
            if image.is_file() and name not in files:
                shutil.copyfile(image, stage / name)
        if target.exists():
            target.rename(Path(tmp) / "previous")
        stage.rename(target)
        archive.replace(DIST / filename)
    print(f"{package_id} {data['version']} -> dist/{filename}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("product", nargs="?", choices=list(PACKAGES))
    args = parser.parse_args()
    for product in ([args.product] if args.product else PACKAGES):
        build(product)
