"""调用 fontTools 的子集化能力裁剪字体。

使用 Python 端的 ``fontTools.subset.Subsetter`` 而非命令行 ``pyftsubset``，
这样不依赖 PATH 里有没有 pyftsubset，且可以直接拿到字体支持/缺失的字符。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont

# 子集化选项：保留排版特性和命名表，避免裁剪后字体在某些环境下渲染异常。
_SUBSET_OPTIONS = {
    "layout_features": ["*"],   # 保留全部 OpenType 排版特性
    "glyph_names": True,
    "symbol_cmap": True,
    "legacy_cmap": True,
    "notdef_glyph": True,
    "notdef_outline": True,
    "recommended_glyphs": True,
    "name_IDs": ["*"],
    "name_legacy": True,
    "name_languages": ["*"],
    "drop_tables": [],
}


@dataclass
class CropOutput:
    """单个输出格式（ttf / woff2）的结果。"""

    format: str
    path: Path
    original_size_bytes: int
    output_size_bytes: int
    saved_percent: float


@dataclass
class CropResult:
    """单个字体的裁剪结果。"""

    input_path: Path
    status: str = "success"            # success / skipped / error
    message: str = ""
    outputs: list[CropOutput] = field(default_factory=list)
    missing_chars: list[str] = field(default_factory=list)


def supported_chars(font_path: Path, chars: str) -> tuple[set[str], set[str]]:
    """返回 (字体支持的字符集合, 字体缺失的字符集合)。"""
    font = TTFont(str(font_path), fontNumber=0, lazy=True)
    try:
        cmap = font.getBestCmap()
    finally:
        font.close()
    available = set(cmap.keys())  # 这是码位集合
    supported = {c for c in chars if ord(c) in available}
    missing = {c for c in chars if ord(c) not in available}
    return supported, missing


def _output_path(output_dir: Path, font_path: Path, fmt: str) -> Path:
    """``SourceHanSans-Regular.ttf`` -> ``SourceHanSans-Regular.cropped.<fmt>``。"""
    stem = font_path.stem
    return output_dir / f"{stem}.cropped.{fmt}"


def _subset_once(font_path: Path, text: str, out_path: Path, flavor: str | None) -> int:
    """对单个字体做一次子集化并写盘，返回输出文件字节数。"""
    options = subset.Options()
    for key, value in _SUBSET_OPTIONS.items():
        setattr(options, key, value)
    if flavor:
        options.flavor = flavor  # "woff2" / "woff"

    font = subset.load_font(str(font_path), options)
    try:
        subsetter = subset.Subsetter(options=options)
        subsetter.populate(text=text)
        subsetter.subset(font)
        subset.save_font(font, str(out_path), options)
    finally:
        font.close()
    return out_path.stat().st_size


def crop_font(
    font_path: Path,
    chars: str,
    output_dir: Path,
    formats: list[str],
    overwrite: bool = True,
) -> CropResult:
    """裁剪单个字体到指定格式列表（``ttf`` / ``woff2``）。

    单个字体失败不会抛出，而是返回 ``status="error"`` 的结果，便于批处理继续。
    """
    output_dir = Path(output_dir)
    result = CropResult(input_path=font_path)

    try:
        original_size = font_path.stat().st_size
        supported, missing = supported_chars(font_path, chars)
        result.missing_chars = sorted(missing)
        crop_text = "".join(sorted(supported))

        if not supported:
            result.status = "error"
            result.message = "字体不支持任何配置字符，已跳过"
            return result

        for fmt in formats:
            out_path = _output_path(output_dir, font_path, fmt)
            if out_path.exists() and not overwrite:
                result.status = "skipped"
                result.message = f"已存在且未开启覆盖: {out_path.name}"
                continue
            flavor = "woff2" if fmt == "woff2" else None
            out_size = _subset_once(font_path, crop_text, out_path, flavor)
            result.outputs.append(
                CropOutput(
                    format=fmt,
                    path=out_path,
                    original_size_bytes=original_size,
                    output_size_bytes=out_size,
                    saved_percent=_saved(original_size, out_size),
                )
            )
    except Exception as exc:  # noqa: BLE001 — 单字体失败不阻断批处理
        result.status = "error"
        result.message = f"{type(exc).__name__}: {exc}"

    return result


def _saved(original: int, output: int) -> float:
    if original <= 0:
        return 0.0
    return round((1 - output / original) * 100, 2)
