"""结果输出：终端彩色渲染，支持 JSON 导出。"""
from __future__ import annotations

import json
import sys
from typing import Optional

from .review import Issue

# ANSI 颜色（Windows 10+ / 现代终端均支持）
SEV_STYLE = {
    "error": ("\033[1;31m", "\033[0m"),   # 红色加粗
    "warning": ("\033[1;33m", "\033[0m"),  # 黄色加粗
    "info": ("\033[1;36m", "\033[0m"),     # 青色加粗
}
BOLD = "\033[1m"
DIM = "\033[2m"
RESET = "\033[0m"

SEV_LABEL = {"error": "错误", "warning": "警告", "info": "提示"}


def _color_enabled() -> bool:
    """判断是否输出颜色（stdout 是 tty 且未禁用）。"""
    return hasattr(sys.stdout, "isatty") and sys.stdout.isatty()


def render_terminal(issues: list[Issue], summary_only: bool = False) -> str:
    """渲染终端输出文本。"""
    use_color = _color_enabled()
    lines: list[str] = []

    if not issues:
        lines.append("✅ 未发现明显问题。")
        return "\n".join(lines)

    # 统计
    counts = {"error": 0, "warning": 0, "info": 0}
    for it in issues:
        counts[it.severity] = counts.get(it.severity, 0) + 1

    header_parts = []
    if counts["error"]:
        header_parts.append(f"{counts['error']} 个错误")
    if counts["warning"]:
        header_parts.append(f"{counts['warning']} 个警告")
    if counts["info"]:
        header_parts.append(f"{counts['info']} 个提示")
    summary = "，".join(header_parts) if header_parts else "0 个问题"
    lines.append(f"🔍 代码审查完成：共 {len(issues)} 个问题（{summary}）")
    lines.append("")

    if summary_only:
        return "\n".join(lines)

    for i, it in enumerate(issues, 1):
        style, reset = SEV_STYLE.get(it.severity, (BOLD, RESET))
        label = SEV_LABEL.get(it.severity, it.severity)

        location = ""
        if it.file or it.line is not None:
            parts = []
            if it.file:
                parts.append(it.file)
            if it.line is not None:
                parts.append(f"第 {it.line} 行")
            location = f"  ({'，'.join(parts)})"

        head = f"[{label}] {it.title}{location}"
        if use_color:
            head = f"{style}{head}{reset}"
        lines.append(f"{i}. {head}")

        if it.description:
            lines.append(f"   {it.description}")
        if it.suggestion:
            lines.append(f"   建议：{it.suggestion}")
        if it.code:
            for cl in it.code.strip().splitlines():
                lines.append(f"      {cl}")
        lines.append("")

    return "\n".join(lines).rstrip()


def render_json(issues: list[Issue]) -> str:
    """输出 JSON。"""
    return json.dumps(
        {"count": len(issues), "issues": [it.to_dict() for it in issues]},
        ensure_ascii=False,
        indent=2,
    )


def print_output(issues: list[Issue], fmt: str = "text",
                 summary_only: bool = False, output_file: Optional[str] = None) -> None:
    """按格式输出结果。"""
    if fmt == "json":
        content = render_json(issues)
    else:
        content = render_terminal(issues, summary_only=summary_only)

    if output_file:
        with open(output_file, "w", encoding="utf-8") as f:
            f.write(content + "\n")
        print(f"结果已写入：{output_file}", file=sys.stderr)
    else:
        print(content)
