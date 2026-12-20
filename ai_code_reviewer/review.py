"""审查核心：构建 prompt、解析模型输出。"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, asdict
from typing import Optional

SYSTEM_PROMPT = """你是一位严谨的资深代码审查专家。请审查用户提供的代码改动（diff 或源码），聚焦真实、可操作的问题。

审查维度：
1. 正确性：逻辑错误、边界条件、空值/异常处理、资源泄漏、并发问题
2. 安全：注入、敏感信息泄露、越权、路径遍历
3. 性能：低效算法、不必要的重复计算、内存浪费
4. 可维护性：命名、重复代码、复杂度过高、可读性
5. 健壮性：错误处理缺失、输入校验不足

要求：
- 只报告真正值得修复的问题，不要凑数；没有明显问题时明确说明"未发现明显问题"。
- 每个问题给出：严重级别（error/warning/info）、所在文件、行号（能定位时）、问题描述、修复建议（附简要代码示例）。
- 严格输出 JSON 数组，不要输出任何 JSON 之外的内容，不要用 markdown 代码块包裹。
- 输出格式示例：
[{"severity":"error","file":"src/a.py","line":12,"title":"除零风险","description":"...","suggestion":"...","code":"..."}]
"""


@dataclass
class Issue:
    """单个审查问题。"""
    severity: str  # error / warning / info
    title: str
    description: str
    suggestion: str = ""
    file: str = ""
    line: Optional[int] = None
    code: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


def build_messages(diff: str, language_hint: Optional[str] = None) -> list[dict[str, str]]:
    """构建发给模型的 messages。"""
    user_prompt = f"""请审查以下代码改动：

```diff
{diff}
```
"""
    if language_hint:
        user_prompt += f"\n（主要语言：{language_hint}）\n"
    user_prompt += "\n请按 system 提示中的格式，输出 JSON 数组。"
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_prompt},
    ]


def parse_issues(raw: str) -> list[Issue]:
    """解析模型输出为 Issue 列表，尽量容错。"""
    # 去掉可能的 markdown 代码块包裹
    cleaned = raw.strip()
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
    cleaned = re.sub(r"\s*```$", "", cleaned)

    # 尝试直接解析
    try:
        data = json.loads(cleaned)
        return _normalize(data)
    except json.JSONDecodeError:
        pass

    # 尝试提取第一个 JSON 数组
    match = re.search(r"\[[\s\S]*\]", cleaned)
    if match:
        try:
            data = json.loads(match.group(0))
            return _normalize(data)
        except json.JSONDecodeError:
            pass

    # 完全解析失败：把原文作为一条 info 返回，避免静默丢失
    return [Issue(severity="info", title="解析失败（原始输出）",
                  description=raw.strip(), suggestion="请检查模型输出格式")]


def _normalize(data) -> list[Issue]:
    """把解析结果归一化为 Issue 列表。"""
    if not isinstance(data, list):
        return []

    issues: list[Issue] = []
    for item in data:
        if not isinstance(item, dict):
            continue
        severity = str(item.get("severity", "info")).lower()
        if severity not in ("error", "warning", "info"):
            severity = "info"
        line_raw = item.get("line")
        try:
            line = int(line_raw) if line_raw not in (None, "") else None
        except (TypeError, ValueError):
            line = None
        issues.append(Issue(
            severity=severity,
            title=str(item.get("title", "")),
            description=str(item.get("description", "")),
            suggestion=str(item.get("suggestion", "")),
            file=str(item.get("file", "")),
            line=line,
            code=str(item.get("code", "")),
        ))
    return issues
