# /// script
# requires-python = ">=3.12"
# dependencies = ["fonttools==4.69.1", "brotli==1.2.1", "uharfbuzz==0.57.0"]
# ///
"""Build the Roman and Mono faces from the official Latin Modern 2.004 OTF zip."""

import argparse
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from fontTools.cffLib.specializer import commandsToProgram, programToCommands
from fontTools.ttLib import TTFont
from fontTools.ttLib.scaleUpem import scale_upem


UPSTREAM_SHA256 = "5b0236051d3728be6616f1b274e3b910473875b5a3ef9382f0ef00384ddb161b"
SHIFT_EM = -0.075
SCALE_NUM, SCALE_DEN = 17, 16


def shift_outlines(font):
    cff = font["CFF "].cff
    cff.desubroutinize()
    top = cff[0]
    dy = round(SHIFT_EM * font["head"].unitsPerEm)
    for glyph in top.CharStrings.values():
        glyph.decompile()
        commands = programToCommands(glyph.program)
        # Type 2 hints and contours use deltas. Move the origin of each once.
        moved_stems = False
        for index, (op, args) in enumerate(commands):
            if op in ("hstem", "hstemhm") and not moved_stems:
                args[0] += dy
                moved_stems = True
            if op == "hmoveto":
                commands[index] = ("rmoveto", [args[0], dy])
                break
            if op in ("vmoveto", "rmoveto"):
                args[-1] += dy
                break
        glyph.setProgram(commandsToProgram(commands))
    for key in ("BlueValues", "OtherBlues", "FamilyBlues", "FamilyOtherBlues"):
        if hasattr(top.Private, key):
            setattr(top.Private, key, [y + dy for y in getattr(top.Private, key)])


def enlarge_face(font):
    # Exact 17/16 without rounding individual CFF deltas or kerning pairs.
    # Scaling the advance as well keeps each glyph centred in its new cell.
    upem = font["head"].unitsPerEm
    scale_upem(font, upem * SCALE_NUM)
    font["head"].unitsPerEm = upem * SCALE_DEN
    top = font["CFF "].cff[0]
    unit = 1 / font["head"].unitsPerEm
    top.FontMatrix = [unit, 0, 0, unit, 0, 0]
    # FontTools leaves these CFF hint parameters in the original grid.
    top.Private.BlueScale /= SCALE_NUM
    top.Private.BlueShift *= SCALE_NUM
    top.Private.BlueFuzz *= SCALE_NUM


def build_face(data, family, style, dest):
    font = TTFont(BytesIO(data), recalcTimestamp=False)
    # Preserve Mono's original baseline and fixed advances.
    if family == "Roman":
        shift_outlines(font)
        enlarge_face(font)
    family_name = "LaTeX Paper " + family
    name = family_name + " " + style
    ps_name = f"LaTeXPaper{family}-" + style.replace(" ", "")
    names = {1: family_name, 2: style, 3: ps_name + "-2", 4: name, 6: ps_name,
             16: family_name, 17: style}
    for record in font["name"].names:
        if record.nameID in names:
            record.string = names[record.nameID].encode(record.getEncoding())
    cff = font["CFF "].cff
    cff.fontNames[0] = ps_name
    cff[0].FamilyName = family_name
    cff[0].FullName = name
    font.flavor = "woff2"
    font.save(dest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--output", type=Path,
                        default=Path(__file__).resolve().parents[1] / "src/themes/latex/fonts",
                        help="write to a separate directory for comparison")
    args = parser.parse_args()
    if sha256(args.archive.read_bytes()).hexdigest() != UPSTREAM_SHA256:
        parser.error("expected the original lm2.004otf.zip (see the font manifest)")
    args.output.mkdir(parents=True, exist_ok=True)
    with ZipFile(args.archive) as original:
        for family, styles in (
            ("Roman", ("Regular", "Italic", "Bold", "Bold Italic")),
            ("Mono", ("Regular", "Italic")),
        ):
            for style in styles:
                slug = style.lower().replace(" ", "")
                source = f"lm{family.lower()}10-{slug}.otf"
                dest = args.output / f"paper-{family.lower()}-{slug}.woff2"
                build_face(original.read(source), family, style, dest)
