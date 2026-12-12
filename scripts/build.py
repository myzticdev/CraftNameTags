"""Build reproducible CraftNameTags datapack archives for Minecraft Java."""
import hashlib
import io
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

NAME = "CraftNameTags"
DIST = Path(__file__).resolve().parents[1] / "dist"
DESCRIPTION = "CraftNameTags by myzticdev - Craft Name Tags from paper and a nugget."
TARGETS = (
    ("1.13-1.13.2", 4),
    ("1.14-1.14.4", 4),
    ("1.15-1.16.1", 5),
    ("1.16.2-1.16.5", 6),
    ("1.17-1.17.1", 7),
    ("1.18-1.18.1", 8),
    ("1.18.2", 9),
    ("1.19-1.19.3", 10),
    ("1.19.4", 12),
    ("1.20-1.20.1", 15),
    ("1.20.2-1.21.11", 18),
)
OVERLAYS = (
    ("modern_result", 41, 47),
    ("singular_recipe", 48, 56),
    ("string_ingredients", 57, 94),
)
NUGGETS = ["minecraft:gold_nugget", "minecraft:iron_nugget"]
PAPER = "minecraft:paper"


def recipe_path(pack_format):
    folder = "recipe" if pack_format >= 48 else "recipes"
    return f"data/craftnametags/{folder}/name_tag.json"


def recipe(pack_format, unqualified_type=False):
    key = {"P": PAPER, "N": NUGGETS}
    if pack_format < 57:
        key = {"P": {"item": PAPER}, "N": [{"item": nugget} for nugget in NUGGETS]}
    result_key = "id" if pack_format >= 41 else "item"
    return {
        "type": "crafting_shaped" if unqualified_type else "minecraft:crafting_shaped",
        "pattern": [" N", "P "],
        "key": key,
        "result": {result_key: "minecraft:name_tag", "count": 1},
    }


def json_bytes(value):
    return (json.dumps(value, indent=2) + "\n").encode()


def pack_files(version, pack_format):
    pack = {"pack_format": pack_format, "description": DESCRIPTION}
    files = {
        recipe_path(pack_format): json_bytes(recipe(pack_format, version == "1.13-1.13.2"))
    }
    metadata = {"pack": pack}
    if pack_format == 18:
        pack.update(
            supported_formats={"min_inclusive": 18, "max_inclusive": 81},
            min_format=[18, 0],
            max_format=[94, 1],
        )
        entries = []
        for directory, low, high in OVERLAYS:
            entries.append({
                "directory": directory,
                "formats": {"min_inclusive": low, "max_inclusive": high},
                "min_format": [low, 0],
                "max_format": [high, 1 if high == 94 else 2147483647],
            })
            files[f"{directory}/{recipe_path(low)}"] = json_bytes(recipe(low))
        metadata["overlays"] = {"entries": entries}
    files["pack.mcmeta"] = json_bytes(metadata)
    return files


def archive(files):
    stream = io.BytesIO()
    with ZipFile(stream, "w") as output:
        for path, data in sorted(files.items()):
            entry = ZipInfo(path)
            entry.external_attr = 0o100644 << 16
            output.writestr(entry, data, compress_type=ZIP_DEFLATED)
    with ZipFile(io.BytesIO(stream.getvalue())) as output:
        if output.testzip() is not None:
            raise ValueError("Archive failed its CRC check")
    return stream.getvalue()


def main():
    outputs = {
        f"{NAME}-{version}.zip": archive(pack_files(version, pack_format))
        for version, pack_format in TARGETS
    }
    outputs["SHA256SUMS.txt"] = "".join(
        f"{hashlib.sha256(data).hexdigest()}  {filename}\n"
        for filename, data in sorted(outputs.items())
    ).encode("ascii")
    outputs[f"{NAME}-myzticdev-All-Versions.zip"] = archive(outputs)
    DIST.mkdir(exist_ok=True)
    for filename, data in outputs.items():
        (DIST / filename).write_bytes(data)
    print(f"Built {len(TARGETS)} Minecraft Java datapack variants.")


if __name__ == "__main__":
    main()
