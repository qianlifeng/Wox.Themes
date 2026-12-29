"""Build one or all Wox theme packages using only the Python standard library."""

import argparse
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parent


def build(folder: Path) -> None:
    """Include only installable resources, with stable order and timestamps."""
    document = folder / "theme.json"
    theme = json.loads(document.read_text(encoding="utf-8"))
    output = ROOT / "dist" / f"{folder.name}.wox-theme"
    output.parent.mkdir(exist_ok=True)
    assets = sorted(
        path
        for path in (folder / "assets").rglob("*")
        if path.is_file() and path.suffix.lower() in {".png", ".jpg", ".jpeg"}
    )
    with ZipFile(output, "w") as archive:
        for path in [document, *assets]:
            entry = ZipInfo(path.relative_to(folder).as_posix())
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, path.read_bytes(), compress_type=ZIP_DEFLATED)
    print(f"{theme['ThemeName']} {theme['Version']} -> {output.relative_to(ROOT)}")


if __name__ == "__main__":
    folders = sorted(path.parent for path in (ROOT / "themes").glob("*/theme.json"))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("theme", nargs="?", choices=[path.name for path in folders])
    args = parser.parse_args()
    for folder in folders:
        if args.theme is None or args.theme == folder.name:
            build(folder)
