"""Extract named assets from a PenguinMod Packager HTML export."""

from __future__ import annotations

import html
import io
import json
from pathlib import Path
import re
import shutil
import zipfile


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT.parent / "initial-scratch.html"
OUTPUT = ROOT / "assets"


def decode_value(code: int) -> int:
    if code == 0x28:
        code = 0x3C
    elif code == 0x29:
        code = 0x3E
    return code - 0x2A


def decode_chunk(raw: str, size: int) -> bytes:
    raw = html.unescape(raw)
    result = bytearray()
    for index in range(0, len(raw), 5):
        values = [decode_value(ord(raw[index + offset])) for offset in range(5)]
        number = (
            values[4] * 85**4
            + values[3] * 85**3
            + values[2] * 85**2
            + values[1] * 85
            + values[0]
        )
        result.extend(number.to_bytes(4, "little"))
    return bytes(result[:size])


def safe_name(name: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_-]+", "_", name.strip()).strip("_")
    return cleaned.lower() or "asset"


def main() -> None:
    source = SOURCE.read_text(encoding="utf-8", errors="replace")
    sizes = [int(value) for value in re.findall(r"decodeChunk\((\d+)\)", source)]
    chunks = re.findall(r'<script data="([^"]*)"', source)
    if len(sizes) != len(chunks):
        raise RuntimeError("Could not match encoded chunks with their sizes")

    archive_data = b"".join(
        decode_chunk(chunk, size) for chunk, size in zip(chunks, sizes)
    )
    archive = zipfile.ZipFile(io.BytesIO(archive_data))
    project = json.loads(archive.read("project.json"))

    if OUTPUT.exists():
        shutil.rmtree(OUTPUT)
    OUTPUT.mkdir()
    manifest: dict[str, dict[str, list[dict[str, object]]]] = {}

    for target in project["targets"]:
        target_key = safe_name(target["name"])
        target_dir = OUTPUT / target_key
        target_dir.mkdir()
        target_manifest = {"costumes": [], "sounds": []}

        for asset_type, source_key in (("costumes", "costumes"), ("sounds", "sounds")):
            for index, asset in enumerate(target.get(source_key, [])):
                extension = Path(asset["md5ext"]).suffix.lower()
                filename = f"{index:02d}_{safe_name(asset['name'])}{extension}"
                (target_dir / filename).write_bytes(archive.read(asset["md5ext"]))
                item: dict[str, object] = {
                    "name": asset["name"],
                    "file": f"{target_key}/{filename}",
                }
                if asset_type == "costumes":
                    item["center"] = [
                        asset.get("rotationCenterX", 0),
                        asset.get("rotationCenterY", 0),
                    ]
                target_manifest[asset_type].append(item)

        manifest[target_key] = target_manifest

    (OUTPUT / "manifest.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8"
    )
    print(f"Extracted assets for {len(manifest)} sprites to {OUTPUT}")


if __name__ == "__main__":
    main()
