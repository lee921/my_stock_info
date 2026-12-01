"""脚本公共引导：保证可从任意工作目录导入项目根目录下的 app 包。"""
from __future__ import annotations

import sys
from pathlib import Path


def ensure_project_root_on_path() -> Path:
    """把项目根目录放到 sys.path 最前面。

    脚本位于 scripts/ 下，Python 会把 scripts/ 放进 sys.path[0]；
    如果先 import app 再调整路径，可能加载到错误的同名包。
    因此所有脚本必须先调用本函数，再 import app.*。
    """
    root = Path(__file__).resolve().parent.parent
    if sys.path[0] != str(root):
        if str(root) in sys.path:
            sys.path.remove(str(root))
        sys.path.insert(0, str(root))
    # 脚本自身目录可能包含同名模块，移出搜索路径
    scripts_dir = str(Path(__file__).resolve().parent)
    if scripts_dir in sys.path[1:]:
        sys.path.remove(scripts_dir)
    return root


def bootstrap() -> None:
    ensure_project_root_on_path()
    from app.core.database import init_db
    from app.core.logger import configure_logging

    configure_logging(False)
    init_db()
