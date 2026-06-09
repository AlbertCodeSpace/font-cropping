"""通用工具：体积格式化、路径与百分比计算。"""

from __future__ import annotations


def human_size(num_bytes: int) -> str:
    """把字节数格式化成人类可读的字符串，例如 ``15.42 MB``。"""
    size = float(num_bytes)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if size < 1024 or unit == "TB":
            if unit == "B":
                return f"{int(size)} {unit}"
            return f"{size:.2f} {unit}"
        size /= 1024
    return f"{size:.2f} TB"


def saved_percent(original: int, output: int) -> float:
    """计算节省比例（百分比，保留两位）。原始为 0 时返回 0。"""
    if original <= 0:
        return 0.0
    return round((1 - output / original) * 100, 2)
