"""命令行入口。"""
from __future__ import annotations

import argparse
import sys
from typing import Optional

from .config import DEFAULT_PROVIDER, PROVIDER_PRESETS, load_config
from .git_utils import (
    GitError,
    format_file_as_diff,
    get_git_diff,
    get_staged_diff,
    read_file_content,
)
from .llm import LLMClient, LLMError
from .output import print_output
from .review import Issue, build_messages, parse_issues


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ai-review",
        description="AI 驱动的代码审查 CLI 工具：对 Git diff 或代码文件调用大模型，自动发现潜在缺陷并给出修复建议。",
    )
    # 输入来源
    src = parser.add_mutually_exclusive_group()
    src.add_argument(
        "--file", "-f", metavar="PATH",
        help="审查指定文件（整个文件内容）。",
    )
    src.add_argument(
        "--diff", "-d", metavar="TEXT",
        help="直接审查一段 diff 文本。",
    )
    src.add_argument(
        "--staged", "-s", action="store_true",
        help="只审查已暂存（git add 后）的改动，而不是未暂存改动。",
    )

    # 模型配置
    parser.add_argument(
        "--provider", "-p", default=None,
        choices=list(PROVIDER_PRESETS.keys()),
        help="模型服务商（默认 %(default)s）。",
    )
    parser.add_argument("--api-key", metavar="KEY", help="API 密钥。")
    parser.add_argument("--base-url", metavar="URL", help="自定义 OpenAI 兼容接口地址。")
    parser.add_argument("--model", "-m", metavar="NAME", help="模型名称。")
    parser.add_argument("--temperature", type=float, default=None, help="采样温度。")
    parser.add_argument("--max-tokens", type=int, default=None, help="最大输出 token 数。")
    parser.add_argument("--timeout", type=int, default=None, help="请求超时（秒）。")

    # 输出
    parser.add_argument(
        "--json", action="store_true", help="以 JSON 格式输出（便于机器处理）。",
    )
    parser.add_argument(
        "--summary-only", action="store_true", help="只输出问题统计摘要，不输出详情。",
    )
    parser.add_argument(
        "--output", "-o", metavar="PATH", help="将结果写入指定文件。",
    )
    parser.add_argument(
        "--no-color", action="store_true", help="禁用彩色输出。",
    )
    parser.add_argument(
        "--language", "-l", metavar="LANG", help="主要语言提示（如 python、go、rust）。",
    )
    return parser


def _collect_diff(args: argparse.Namespace) -> tuple[str, Optional[str]]:
    """收集待审查内容，返回 (diff文本, 文件路径或None)。"""
    if args.file:
        return format_file_as_diff(args.file), args.file
    if args.diff:
        return args.diff, None
    # 默认：git 工作区改动
    try:
        if args.staged:
            diff = get_staged_diff()
        else:
            diff = get_git_diff()
    except GitError as exc:
        print(f"错误：{exc}", file=sys.stderr)
        sys.exit(2)
    return diff, None


def _run_review(client: LLMClient, diff: str, language: Optional[str],
                stream: bool) -> list[Issue]:
    """调用模型并解析结果。"""
    messages = build_messages(diff, language)
    if stream:
        full = ""
        for chunk in client.chat_stream(messages):
            full += chunk
            # 流式输出原始内容到 stderr，便于观察（可选，默认关闭干扰）
            # 这里不逐字打印，避免污染最终格式化输出
        raw = full
    else:
        raw = client.chat(messages)
    return parse_issues(raw)


def main(argv: Optional[list[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    # 收集待审查内容
    diff, _ = _collect_diff(args)

    if not diff.strip():
        print("没有可审查的内容：工作区干净，或指定文件为空。", file=sys.stderr)
        return 0

    # 加载配置
    cfg = load_config(
        provider=args.provider,
        api_key=args.api_key,
        base_url=args.base_url,
        model=args.model,
    )
    if args.temperature is not None:
        cfg.temperature = args.temperature
    if args.max_tokens is not None:
        cfg.max_tokens = args.max_tokens
    if args.timeout is not None:
        cfg.timeout = args.timeout

    # 无 API key 的 provider 需要提示（ollama 等本地除外）
    if cfg.api_key is None and cfg.provider not in ("ollama",):
        preset = PROVIDER_PRESETS.get(cfg.provider, {})
        env_key = preset.get("env_key", "")
        print(
            f"错误：未提供 API 密钥。请通过 --api-key 传入，"
            f"或设置环境变量 {env_key}。",
            file=sys.stderr,
        )
        return 2

    try:
        client = LLMClient(cfg)
        print(f"正在使用 {cfg.provider} / {client.model} 进行代码审查...", file=sys.stderr)
        issues = _run_review(client, diff, args.language, stream=cfg.stream)
    except LLMError as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 1

    fmt = "json" if args.json else "text"
    print_output(issues, fmt=fmt, summary_only=args.summary_only, output_file=args.output)
    return 0


if __name__ == "__main__":
    sys.exit(main())
