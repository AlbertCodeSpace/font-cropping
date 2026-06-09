"""命令行入口：解析参数，串联 扫描配置 → 扫描字体 → 裁剪 → 输出。"""

from __future__ import annotations

import argparse
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path

from . import __version__
from .config_loader import load_config
from .font_cropper import crop_font
from .font_scanner import scan_fonts
from .reporter import print_summary, write_artifacts

# 支持的输出格式。
FORMAT_CHOICES = ("ttf", "woff2", "both")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="font-cropping",
        description="游戏字体裁剪 / 子集化工具：按 config 字符裁剪 input 字体到 output。",
    )
    parser.add_argument("--input", default="input", help="原始字体目录（默认 input）")
    parser.add_argument("--config", default="config", help="字符配置目录（默认 config）")
    parser.add_argument("--output", default="output", help="输出目录（默认 output）")
    parser.add_argument(
        "--format",
        default="both",
        choices=FORMAT_CHOICES,
        help="输出格式：ttf / woff2 / both（默认 both）",
    )
    parser.add_argument(
        "--no-overwrite",
        action="store_true",
        help="output 已有同名文件时跳过而非覆盖",
    )
    parser.add_argument("--verbose", action="store_true", help="输出更详细的信息")
    parser.add_argument(
        "--version", action="version", version=f"font-cropping v{__version__}"
    )
    return parser


def _formats(arg: str) -> list[str]:
    if arg == "both":
        return ["ttf", "woff2"]
    return [arg]


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    # fontTools 子集化时会对无法处理的表打 WARNING（如 "LTSH ... dropped"），
    # 这些是正常裁剪行为，非 verbose 模式下静默以保持控制台干净。
    logging.getLogger("fontTools.subset").setLevel(
        logging.INFO if args.verbose else logging.ERROR
    )

    base = Path.cwd()
    input_dir = (base / args.input).resolve()
    config_dir = (base / args.config).resolve()
    output_dir = (base / args.output).resolve()

    # 1. 扫描配置
    try:
        config = load_config(config_dir)
    except FileNotFoundError as exc:
        print(f"[错误] {exc}", file=sys.stderr)
        return 1

    if config.unique_char_count == 0:
        print(
            "[错误] config 中没有可用字符。请在 config/*.txt 写入要保留的字符后重试。",
            file=sys.stderr,
        )
        return 1

    # 2. 扫描字体
    try:
        fonts = scan_fonts(input_dir)
    except FileNotFoundError as exc:
        print(f"[错误] {exc}", file=sys.stderr)
        return 1

    if not fonts:
        print(
            f"[错误] input 目录没有字体文件（支持 .ttf/.otf/.woff/.woff2）: {input_dir}",
            file=sys.stderr,
        )
        return 1

    # 3. 裁剪
    output_dir.mkdir(parents=True, exist_ok=True)
    formats = _formats(args.format)
    results = []
    for font_path in fonts:
        if args.verbose:
            print(f"[裁剪] {font_path.name} -> {', '.join(formats)} ...", file=sys.stderr)
        results.append(
            crop_font(
                font_path,
                config.text,
                output_dir,
                formats,
                overwrite=not args.no_overwrite,
            )
        )

    # 4. 写产物 + 打印统计
    generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    write_artifacts(config, results, output_dir, generated_at)
    print_summary(config, fonts, results, output_dir)

    # 任一字体出错则返回非零，便于接入构建流程时感知失败。
    has_error = any(r.status == "error" for r in results)
    return 2 if has_error else 0


if __name__ == "__main__":
    raise SystemExit(main())
