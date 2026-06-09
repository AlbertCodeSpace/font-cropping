"""控制台统计输出、report.json、chars.final.txt、missing-chars.txt 的生成。"""

from __future__ import annotations

import json
from pathlib import Path

from . import __version__
from .config_loader import ConfigResult
from .font_cropper import CropResult
from .utils import human_size


def print_summary(
    config: ConfigResult,
    fonts: list[Path],
    results: list[CropResult],
    output_dir: Path,
) -> None:
    """打印统计信息到控制台。"""
    print(f"font-cropping v{__version__}\n")

    print("[Config]")
    print(f"- config files: {len(config.files)}")
    for f in config.files:
        print(f"  - {f.name}")
    print(f"- total raw chars: {config.raw_char_count}")
    print(f"- unique chars: {config.unique_char_count}\n")

    print("[Input]")
    print(f"- fonts found: {len(fonts)}")
    for f in fonts:
        print(f"  - {f.name}")
    print()

    print("[Cropping]")
    for res in results:
        print(res.input_path.name)
        if res.outputs:
            original = res.outputs[0].original_size_bytes
            print(f"- original size: {human_size(original)}")
            for out in res.outputs:
                label = f"output {out.format}:".ljust(16)
                print(f"- {label}{human_size(out.output_size_bytes)}")
            best = max(res.outputs, key=lambda o: o.saved_percent)
            print(f"- saved:         {best.saved_percent}%")
        if res.missing_chars:
            preview = "".join(res.missing_chars[:20])
            more = "..." if len(res.missing_chars) > 20 else ""
            print(f"- missing chars: {len(res.missing_chars)} ({preview}{more})")
        print(f"- status:        {res.status}")
        if res.message:
            print(f"- note:          {res.message}")
        print()

    print("[Output]")
    for res in results:
        for out in res.outputs:
            print(f"- {_rel(out.path, output_dir.parent)}")
    print(f"- {_rel(output_dir / 'chars.final.txt', output_dir.parent)}")
    print(f"- {_rel(output_dir / 'report.json', output_dir.parent)}")
    print("\nDone.")


def write_artifacts(
    config: ConfigResult,
    results: list[CropResult],
    output_dir: Path,
    generated_at: str,
) -> None:
    """写出 chars.final.txt、missing-chars.txt、report.json。"""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # 最终字符集，便于人工检查。
    (output_dir / "chars.final.txt").write_text(config.text, encoding="utf-8")

    # 缺失字符汇总（按字体）。
    missing_lines: list[str] = []
    for res in results:
        if res.missing_chars:
            missing_lines.append(f"# {res.input_path.name}")
            missing_lines.append("".join(res.missing_chars))
            missing_lines.append("")
    missing_path = output_dir / "missing-chars.txt"
    if missing_lines:
        missing_path.write_text("\n".join(missing_lines), encoding="utf-8")
    elif missing_path.exists():
        missing_path.unlink()  # 没有缺失则清理旧文件

    # report.json
    report = {
        "project": "font-cropping",
        "generatedAt": generated_at,
        "config": {
            "files": [f.name for f in config.files],
            "rawCharCount": config.raw_char_count,
            "uniqueCharCount": config.unique_char_count,
            "uniqueChars": config.text,
        },
        "fonts": [
            {
                "input": _as_posix_tail(res.input_path),
                "status": res.status,
                "message": res.message,
                "missingCharCount": len(res.missing_chars),
                "outputs": [
                    {
                        "format": out.format,
                        "path": _as_posix_tail(out.path),
                        "originalSizeBytes": out.original_size_bytes,
                        "outputSizeBytes": out.output_size_bytes,
                        "savedPercent": out.saved_percent,
                    }
                    for out in res.outputs
                ],
            }
            for res in results
        ],
    }
    (output_dir / "report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def _rel(path: Path, base: Path) -> str:
    try:
        return path.relative_to(base).as_posix()
    except ValueError:
        return path.as_posix()


def _as_posix_tail(path: Path) -> str:
    """返回形如 ``input/Foo.ttf`` / ``output/Foo.cropped.ttf`` 的相对显示路径。"""
    parts = path.parts
    if len(parts) >= 2:
        return Path(*parts[-2:]).as_posix()
    return path.name
