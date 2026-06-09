#!/usr/bin/env python3
"""简化运行入口：``python run.py [可选参数]``。

等价于 ``python -m src.main``，方便不熟悉模块运行方式的用户直接执行。
"""

import sys
from pathlib import Path

# 确保从项目根目录运行时能导入 src 包。
sys.path.insert(0, str(Path(__file__).resolve().parent))

from src.main import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
