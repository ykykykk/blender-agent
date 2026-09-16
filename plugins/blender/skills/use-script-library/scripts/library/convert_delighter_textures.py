#!/usr/bin/env python3
"""Convert De-Lighter texture pages to uniform, real JPEG files in place."""

from __future__ import annotations

import argparse
import os
import sys
import tempfile
from pathlib import Path

try:
    from PIL import Image, ImageOps
except ImportError as exc:
    raise SystemExit(
        "缺少 Pillow。请先运行：python -m pip install Pillow"
    ) from exc


DEFAULT_MTL = Path(
    r"E:\Download\qianjin\terra_b3dms\Blender_最高精度"
    r"\obj\terra_b3dms_combine.mtl"
)


def texture_paths_from_mtl(mtl_path: Path) -> list[Path]:
    """Return unique map_Kd texture paths in their original order."""
    texture_paths: list[Path] = []
    seen: set[Path] = set()

    with mtl_path.open("r", encoding="utf-8-sig", errors="replace") as stream:
        for line in stream:
            stripped = line.strip()
            if not stripped.lower().startswith("map_kd "):
                continue

            # These exported MTL records contain plain paths without map options.
            raw_path = stripped.split(maxsplit=1)[1].strip().strip('"')
            texture_path = Path(raw_path)
            if not texture_path.is_absolute():
                texture_path = mtl_path.parent / texture_path
            texture_path = texture_path.resolve()

            if texture_path not in seen:
                seen.add(texture_path)
                texture_paths.append(texture_path)

    return texture_paths


def convert_in_place(path: Path, target_size: int, quality: int) -> tuple[str, str]:
    """Convert one image via a same-directory temporary file and os.replace()."""
    if not path.is_file():
        raise FileNotFoundError(path)

    with Image.open(path) as source:
        source.load()
        old_description = f"{source.format} {source.width}x{source.height}"
        if source.format == "JPEG" and source.size == (target_size, target_size):
            return old_description, "已符合要求，跳过"

        image = ImageOps.exif_transpose(source)

        if image.size != (target_size, target_size):
            image = image.resize(
                (target_size, target_size),
                resample=Image.Resampling.LANCZOS,
            )

        if image.mode != "RGB":
            if "A" in image.getbands():
                background = Image.new("RGB", image.size, "white")
                background.paste(image, mask=image.getchannel("A"))
                image = background
            else:
                image = image.convert("RGB")

        fd, temp_name = tempfile.mkstemp(
            prefix=f".{path.stem}.",
            suffix=".tmp.jpg",
            dir=path.parent,
        )
        os.close(fd)
        temp_path = Path(temp_name)

        try:
            image.save(
                temp_path,
                format="JPEG",
                quality=quality,
                subsampling=0,
                optimize=True,
            )

            # Validate the completed temporary image before replacing the source.
            with Image.open(temp_path) as check:
                check.load()
                if check.format != "JPEG":
                    raise RuntimeError(f"临时文件不是 JPEG：{temp_path}")
                if check.size != (target_size, target_size):
                    raise RuntimeError(
                        f"临时文件尺寸错误：{check.size}，预期 "
                        f"{target_size}x{target_size}"
                    )

            os.replace(temp_path, path)
        finally:
            temp_path.unlink(missing_ok=True)

    return old_description, f"JPEG {target_size}x{target_size}"


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "读取 MTL 的 map_Kd，将所有贴图转换为真正的 JPEG，统一尺寸后覆盖原图。"
        )
    )
    parser.add_argument(
        "--mtl",
        type=Path,
        default=DEFAULT_MTL,
        help=f"MTL 文件路径（默认：{DEFAULT_MTL}）",
    )
    parser.add_argument(
        "--size",
        type=int,
        default=1024,
        help="输出宽高，默认 1024",
    )
    parser.add_argument(
        "--quality",
        type=int,
        default=100,
        choices=range(1, 101),
        metavar="1-100",
        help="JPEG 质量，默认 100",
    )
    args = parser.parse_args()

    mtl_path = args.mtl.resolve()
    if not mtl_path.is_file():
        print(f"找不到 MTL：{mtl_path}", file=sys.stderr)
        return 2
    if args.size <= 0:
        print("--size 必须大于 0", file=sys.stderr)
        return 2

    texture_paths = texture_paths_from_mtl(mtl_path)
    if not texture_paths:
        print(f"MTL 中没有找到 map_Kd：{mtl_path}", file=sys.stderr)
        return 2

    print(f"MTL：{mtl_path}")
    print(f"贴图数量：{len(texture_paths)}")
    print("开始转换并覆盖原图……")

    converted = 0
    failed: list[tuple[Path, str]] = []
    for index, texture_path in enumerate(texture_paths, start=1):
        try:
            old_description, new_description = convert_in_place(
                texture_path,
                target_size=args.size,
                quality=args.quality,
            )
            converted += 1
            print(
                f"[{index:03d}/{len(texture_paths):03d}] "
                f"{texture_path.name}: {old_description} -> {new_description}"
            )
        except Exception as exc:  # Continue so the final report lists every failure.
            failed.append((texture_path, str(exc)))
            print(
                f"[{index:03d}/{len(texture_paths):03d}] "
                f"失败 {texture_path}: {exc}",
                file=sys.stderr,
            )

    print(f"\n完成：成功 {converted}，失败 {len(failed)}")
    if failed:
        for path, message in failed:
            print(f"- {path}: {message}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
