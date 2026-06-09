"""读取并合并 config 目录下的字符配置。

规则：
- 递归扫描 ``config/**/*.txt``。
- 保留空格。
- 忽略换行符 ``\\n``、回车符 ``\\r``、制表符 ``\\t`` 等控制字符。
- 去重，并按「首次出现顺序」保存，便于排查字符来源。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

# 默认忽略的控制字符（换行、回车、制表符）。空格 (\x20) 不在其中，会被保留。
IGNORED_CHARS = {"\n", "\r", "\t", "\f", "\v"}


@dataclass
class ConfigResult:
    """config 扫描结果。"""

    files: list[Path] = field(default_factory=list)
    raw_char_count: int = 0          # 去重前的字符总数（不含被忽略的控制字符）
    unique_chars: list[str] = field(default_factory=list)  # 按首次出现顺序

    @property
    def unique_char_count(self) -> int:
        return len(self.unique_chars)

    @property
    def text(self) -> str:
        """拼接成裁剪用的字符串。"""
        return "".join(self.unique_chars)


def load_config(config_dir: Path) -> ConfigResult:
    """扫描并合并 config 目录下的所有 ``.txt``。

    抛出 ``FileNotFoundError`` 当目录不存在；返回的 ``ConfigResult`` 可能为空，
    由调用方决定是否终止（空配置应终止运行）。
    """
    config_dir = Path(config_dir)
    if not config_dir.exists():
        raise FileNotFoundError(f"config 目录不存在: {config_dir}")

    result = ConfigResult()
    seen: set[str] = set()

    # 排序保证多次运行结果稳定；文件内仍按出现顺序。
    txt_files = sorted(config_dir.rglob("*.txt"))
    for txt in txt_files:
        try:
            content = txt.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            content = txt.read_text(encoding="utf-8", errors="ignore")
        result.files.append(txt)

        for ch in content:
            if ch in IGNORED_CHARS:
                continue
            result.raw_char_count += 1
            if ch not in seen:
                seen.add(ch)
                result.unique_chars.append(ch)

    return result
