"""基础单元测试：配置合并 / 去重 / 空格保留 / 工具函数。

不依赖任何字体二进制，可在 CI 中快速运行：
    python -m pytest        （或）    python tests/test_basic.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.config_loader import load_config  # noqa: E402
from src.utils import human_size, saved_percent  # noqa: E402


def test_dedup_and_space_preserved(tmp_path):
    cfg = tmp_path / "config"
    cfg.mkdir()
    (cfg / "a.txt").write_text("abc abc\n", encoding="utf-8")
    (cfg / "b.txt").write_text("cde\t", encoding="utf-8")

    result = load_config(cfg)

    # raw 不含换行/制表符，但含空格；a.txt: "abc abc" = 7，b.txt: "cde" = 3
    assert result.raw_char_count == 10
    # 去重后：a b c (空格) d e
    assert result.unique_char_count == 6
    assert " " in result.unique_chars            # 空格被保留
    assert "\n" not in result.unique_chars       # 换行被忽略
    assert "\t" not in result.unique_chars       # 制表符被忽略
    # 首次出现顺序
    assert result.unique_chars[:3] == ["a", "b", "c"]


def test_first_seen_order_across_files(tmp_path):
    cfg = tmp_path / "config"
    cfg.mkdir()
    (cfg / "1.txt").write_text("xy", encoding="utf-8")
    (cfg / "2.txt").write_text("yz", encoding="utf-8")
    result = load_config(cfg)
    assert result.text == "xyz"


def test_empty_config(tmp_path):
    cfg = tmp_path / "config"
    cfg.mkdir()
    result = load_config(cfg)
    assert result.unique_char_count == 0


def test_human_size():
    assert human_size(0) == "0 B"
    assert human_size(512) == "512 B"
    assert human_size(1536) == "1.50 KB"
    assert human_size(15 * 1024 * 1024) == "15.00 MB"


def test_saved_percent():
    assert saved_percent(1000, 10) == 99.0
    assert saved_percent(0, 10) == 0.0


if __name__ == "__main__":
    import tempfile

    failures = 0
    for name, fn in list(globals().items()):
        if not name.startswith("test_") or not callable(fn):
            continue
        try:
            if "tmp_path" in fn.__code__.co_varnames[: fn.__code__.co_argcount]:
                with tempfile.TemporaryDirectory() as d:
                    fn(Path(d))
            else:
                fn()
            print(f"PASS {name}")
        except AssertionError as exc:
            failures += 1
            print(f"FAIL {name}: {exc}")
    sys.exit(1 if failures else 0)
