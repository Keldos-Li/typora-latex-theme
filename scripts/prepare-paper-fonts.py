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

from fontTools.cffLib.specializer import (
    commandsToProgram, generalizeCommands, programToCommands, specializeCommands,
)
from fontTools.ttLib import TTFont
from fontTools.ttLib.scaleUpem import ScalerVisitor


UPSTREAM_SHA256 = "5b0236051d3728be6616f1b274e3b910473875b5a3ef9382f0ef00384ddb161b"
SHIFT_EM = -0.075
ROMAN_SCALE = 1.03
ROMAN_UPM = 2048


def scale_stems(args, scale, offset):
    """Scale absolute stem edges, then encode them as Type 2 deltas."""
    result = []
    previous = 0
    for delta, width in zip(args[::2], args[1::2], strict=True):
        start = offset + delta
        offset = start + width
        left, right = scale(start), scale(offset)
        # Ghost hints encode a single edge with a special negative width.
        if width == -21:
            left = right + 21
        elif width == -20:
            right = left - 20
        result.extend((left - previous, right - left))
        previous = right
    return result


def roman_program(glyph, advance, scale, dy):
    # Generalize compact operators to relative (x, y) pairs. Round absolute
    # points so errors don't accumulate across curves and contours.
    glyph.decompile()
    commands = generalizeCommands(programToCommands(glyph.program))
    source = [0, dy]
    target = [0, 0]
    for op, args in commands:
        if op in ("rmoveto", "rlineto", "rrcurveto"):
            for i, delta in enumerate(args):
                axis = i % 2
                source[axis] += delta
                point = scale(source[axis])
                args[i] = point - target[axis]
                target[axis] = point
        elif op in ("hstem", "hstemhm"):
            args[:] = scale_stems(args, scale, dy)
        elif op in ("vstem", "vstemhm") or (not op and len(args) > 1):
            # Vertical stems can also appear implicitly before a hint mask.
            args[:] = scale_stems(args, scale, 0)
        elif not op and isinstance(args[0], (int, float)):
            # Use hmtx even when the source CFF width is fractional.
            args[0] = scale(advance) - scale(glyph.private.nominalWidthX)
    return commandsToProgram(specializeCommands(commands, generalizeFirst=False))


def prepare_roman(font):
    upem = font["head"].unitsPerEm
    dy = round(SHIFT_EM * upem)
    scaler = ScalerVisitor(ROMAN_UPM * ROMAN_SCALE / upem)
    cff = font["CFF "].cff
    cff.desubroutinize()
    top = cff[0]
    programs = {}
    for name in font.getGlyphOrder():
        advance, _ = font["hmtx"][name]
        programs[name] = roman_program(top.CharStrings[name], advance, scaler.scale, dy)
    for key in ("BlueValues", "OtherBlues", "FamilyBlues", "FamilyOtherBlues"):
        if hasattr(top.Private, key):
            setattr(top.Private, key, [y + dy for y in getattr(top.Private, key)])

    # Scale metrics, kerning and hint zones together. Replace FontTools'
    # independently rounded CFF deltas with the point-rounded programs.
    scaler.visit(font)
    for name, program in programs.items():
        top.CharStrings[name].setProgram(program)
    font["head"].unitsPerEm = ROMAN_UPM
    unit = 1 / ROMAN_UPM
    top.FontMatrix = [unit, 0, 0, unit, 0, 0]
    top.Private.BlueScale /= scaler.scaleFactor
    top.Private.BlueShift = scaler.scale(top.Private.BlueShift)
    top.Private.BlueFuzz = scaler.scale(top.Private.BlueFuzz)


def build_face(data, family, style, dest):
    font = TTFont(BytesIO(data), recalcTimestamp=False)
    # Preserve Mono's original baseline and fixed advances.
    if family == "Roman":
        prepare_roman(font)
    family_name = "LaTeX Paper " + family
    name = family_name + " " + style
    ps_name = f"LaTeXPaper{family}-" + style.replace(" ", "")
    unique_id = ps_name + ("-3" if family == "Roman" else "-2")
    names = {1: family_name, 2: style, 3: unique_id, 4: name, 6: ps_name,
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
