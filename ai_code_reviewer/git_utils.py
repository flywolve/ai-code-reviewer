"""获取待审查的代码内容：git diff 或指定文件。"""
from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Optional


class GitError(Exception):
    """git 相关错误。"""


def get_git_diff(
    repo_path: str = ".",
    staged: bool = False,
    ignore_patterns: Optional[list[str]] = None,
) -> str:
    """获取 git 工作区改动。

    Args:
        repo_path: 仓库路径。
        staged: True 表示只取已暂存(staged)的改动，False 取未暂存改动。
        ignore_patterns: 忽略的文件 glob 模式列表。
    """
    ignore_patterns = ignore_patterns or []
    cmd = ["git", "-C", repo_path, "diff"]
    if staged:
        cmd.append("--cached")
    cmd.append("--unified=5")
    cmd.extend(["--", "."])
    for pat in ignore_patterns:
        cmd.append(f":(exclude){pat}")

    try:
        result = subprocess.run(
            cmd, capture_output=True, text=True, encoding="utf-8", errors="replace"
        )
    except FileNotFoundError as exc:
        raise GitError("未找到 git 命令，请确认已安装 git 并加入 PATH。") from exc

    if result.returncode != 0:
        raise GitError(f"git diff 执行失败：{result.stderr.strip()}")

    return result.stdout


def get_staged_diff(repo_path: str = ".", ignore_patterns: Optional[list[str]] = None) -> str:
    return get_git_diff(repo_path, staged=True, ignore_patterns=ignore_patterns)


def read_file_content(path: str) -> str:
    """读取单个文件内容。"""
    p = Path(path)
    if not p.is_file():
        raise FileNotFoundError(f"文件不存在：{path}")
    try:
        return p.read_text(encoding="utf-8", errors="replace")
    except UnicodeDecodeError:
        # 二进制文件退化为提示
        return f"[二进制文件，无法以文本读取] {p.name}"


def format_file_as_diff(path: str) -> str:
    """把整个文件内容包装成 diff 风格，便于模型审查。"""
    p = Path(path)
    content = read_file_content(path)
    lines = content.splitlines()
    # 生成一个伪 diff：所有行都是新增行
    diff_lines = [f"diff --git a/{p.name} b/{p.name}",
                  f"new file mode 100644",
                  f"--- /dev/null",
                  f"+++ b/{p.name}",
                  f"@@ -0,0 +1,{len(lines)} @@"]
    diff_lines.extend(f"+{line}" for line in lines)
    return "\n".join(diff_lines)
