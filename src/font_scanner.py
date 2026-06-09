"""扫描 input 目录下的字体文件。"""

from __future__ import annotations

from pathlib import Path

FONT_EXTENSIONS = {".ttf", ".otf", ".woff", ".woff2"}


def scan_fonts(input_dir: Path) -> list[Path]:
    """返回 input 目录下所有受支持的字体文件（按文件名排序）。

    抛出 ``FileNotFoundError`` 当目录不存在。返回空列表表示没有字体，
    由调用方决定是否终止运行。
    """
    input_dir = Path(input_dir)
    if not input_dir.exists():
        raise FileNotFoundError(f"input 目录不存在: {input_dir}")

    fonts = [
        p
        for p in sorted(input_dir.iterdir())
        if p.is_file() and p.suffix.lower() in FONT_EXTENSIONS
    ]
    return fonts
