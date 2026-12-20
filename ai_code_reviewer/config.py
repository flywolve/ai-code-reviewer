"""配置加载：多 provider 支持、配置文件 + 环境变量优先级。

配置来源优先级（从高到低）：
1. 命令行参数（--provider / --api-key / --model / --base-url）
2. 环境变量（AI_REVIEW_API_KEY 等）
3. 配置文件（~/.ai-review.json 或项目根目录 ai-review.json）
4. 内置默认值

内置 provider 预设（OpenAI 兼容接口，均可通过 base_url 指向任意兼容服务）：
    deepseek  -> https://api.deepseek.com/v1
    openai    -> https://api.openai.com/v1
    dashscope -> https://dashscope.aliyuncs.com/compatible-mode/v1  (通义千问)
    ollama    -> http://localhost:11434/v1  (本地模型)
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

# OpenAI 兼容接口的内置 provider 预设
PROVIDER_PRESETS: dict[str, dict[str, str]] = {
    "deepseek": {
        "base_url": "https://api.deepseek.com/v1",
        "default_model": "deepseek-flash",
        "env_key": "DEEPSEEK_API_KEY",
    },
    "openai": {
        "base_url": "https://api.openai.com/v1",
        "default_model": "gpt-4o-mini",
        "env_key": "OPENAI_API_KEY",
    },
    "dashscope": {
        "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
        "default_model": "qwen-plus",
        "env_key": "DASHSCOPE_API_KEY",
    },
    "ollama": {
        "base_url": "http://localhost:11434/v1",
        "default_model": "llama3.1",
        "env_key": None,  # 本地模型无需 key
    },
}

DEFAULT_PROVIDER = "deepseek"

CONFIG_FILENAMES = ("ai-review.json", ".ai-review.json")


@dataclass
class ReviewConfig:
    """审查工具的运行配置。"""

    provider: str = DEFAULT_PROVIDER
    api_key: Optional[str] = None
    base_url: Optional[str] = None
    model: Optional[str] = None
    temperature: float = 0.2
    max_tokens: int = 4096
    timeout: int = 120
    # 是否流式输出
    stream: bool = True
    # 忽略的文件模式（glob），用于过滤 git diff
    ignore_patterns: list[str] = field(default_factory=list)

    def resolved_base_url(self) -> str:
        if self.base_url:
            return self.base_url.rstrip("/")
        preset = PROVIDER_PRESETS.get(self.provider, {})
        return preset.get("base_url", "").rstrip("/")

    def resolved_model(self) -> str:
        if self.model:
            return self.model
        preset = PROVIDER_PRESETS.get(self.provider, {})
        return preset.get("default_model", "")


def _merge_config(base: ReviewConfig, override: dict[str, Any]) -> ReviewConfig:
    """把 dict 覆盖到 ReviewConfig 上，只覆盖显式给出的键。"""
    for key, value in override.items():
        if hasattr(base, key) and value is not None:
            setattr(base, key, value)
    return base


def load_config(
    provider: Optional[str] = None,
    api_key: Optional[str] = None,
    base_url: Optional[str] = None,
    model: Optional[str] = None,
    config_file: Optional[str] = None,
) -> ReviewConfig:
    """按优先级加载配置。"""
    cfg = ReviewConfig()

    # 1. 配置文件（最低优先级，仍高于内置默认）
    file_cfg = _load_config_file(config_file)
    if file_cfg:
        cfg = _merge_config(cfg, file_cfg)

    # 2. 环境变量
    env_cfg: dict[str, Any] = {}
    if provider:
        env_cfg["provider"] = provider
    if api_key:
        env_cfg["api_key"] = api_key
    elif provider and PROVIDER_PRESETS.get(provider, {}).get("env_key"):
        env_cfg["api_key"] = os.environ.get(PROVIDER_PRESETS[provider]["env_key"])
    if base_url:
        env_cfg["base_url"] = base_url
    if model:
        env_cfg["model"] = model
    cfg = _merge_config(cfg, env_cfg)

    # 3. 若仍未指定 provider，尝试从环境变量推断
    if not provider:
        cfg.provider = _infer_provider_from_env(cfg.provider)

    # 4. 兜底：如果没指定 api_key，且 provider 有 env_key，从环境取
    if cfg.api_key is None:
        preset = PROVIDER_PRESETS.get(cfg.provider, {})
        env_key = preset.get("env_key")
        if env_key:
            cfg.api_key = os.environ.get(env_key)

    return cfg


def _infer_provider_from_env(fallback: str) -> str:
    """根据已设置的环境变量推断 provider。"""
    for name, preset in PROVIDER_PRESETS.items():
        env_key = preset.get("env_key")
        if env_key and os.environ.get(env_key):
            return name
    return fallback


def _load_config_file(config_file: Optional[str]) -> Optional[dict[str, Any]]:
    """加载配置文件，返回 dict 或 None。"""
    candidates: list[Path] = []
    if config_file:
        candidates.append(Path(config_file).expanduser())
    else:
        for name in CONFIG_FILENAMES:
            candidates.append(Path(name))
            candidates.append(Path.home() / name)

    for path in candidates:
        if path.is_file():
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                if isinstance(data, dict):
                    return data
            except (json.JSONDecodeError, OSError):
                continue
    return None
