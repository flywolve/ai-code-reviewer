"""AI 代码审查器 —— 用大模型对代码改动做自动化审查。

用法:
    ai-review                    # 审查当前 git 工作区的改动
    ai-review --file main.py     # 审查指定文件
    ai-review --diff "..."       # 审查一段 diff 文本
    ai-review --provider deepseek
"""
from .cli import main

__version__ = "0.1.0"
__all__ = ["main", "__version__"]
