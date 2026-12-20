"""LLM 客户端：OpenAI 兼容接口，支持流式与非流式。

仅依赖 requests，不引入额外 SDK，保证轻量、可移植。
"""
from __future__ import annotations

import json
from typing import Any, Iterator, Optional

import requests

from .config import ReviewConfig


class LLMError(Exception):
    """LLM 调用错误，携带可读信息。"""

    def __init__(self, message: str, status: Optional[int] = None):
        super().__init__(message)
        self.status = status


class LLMClient:
    """OpenAI 兼容的聊天补全客户端。"""

    def __init__(self, config: ReviewConfig):
        self.config = config
        self.base_url = config.resolved_base_url()
        self.model = config.resolved_model()
        self.api_key = config.api_key
        if not self.base_url:
            raise LLMError(
                f"未找到 provider '{config.provider}' 的 base_url，"
                f"请通过 --base-url 指定，或在配置文件中配置。"
            )
        if not self.model:
            raise LLMError(
                f"未找到 provider '{config.provider}' 的默认模型，"
                f"请通过 --model 指定。"
            )

    def _headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers

    def _payload(self, messages: list[dict[str, str]], stream: bool) -> dict[str, Any]:
        return {
            "model": self.model,
            "messages": messages,
            "stream": stream,
            "temperature": self.config.temperature,
            "max_tokens": self.config.max_tokens,
        }

    def chat(self, messages: list[dict[str, str]]) -> str:
        """非流式调用，返回完整回复文本。"""
        url = f"{self.base_url}/chat/completions"
        try:
            resp = requests.post(
                url,
                headers=self._headers(),
                json=self._payload(messages, stream=False),
                timeout=self.config.timeout,
            )
        except requests.RequestException as exc:
            raise LLMError(f"网络请求失败：{exc}") from exc

        if resp.status_code != 200:
            raise LLMError(
                self._format_http_error(resp), status=resp.status_code
            )
        data = resp.json()
        try:
            return data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise LLMError(f"响应格式异常：{data}") from exc

    def chat_stream(self, messages: list[dict[str, str]]) -> Iterator[str]:
        """流式调用，逐段 yield 回复文本。"""
        url = f"{self.base_url}/chat/completions"
        try:
            resp = requests.post(
                url,
                headers=self._headers(),
                json=self._payload(messages, stream=True),
                timeout=self.config.timeout,
                stream=True,
            )
        except requests.RequestException as exc:
            raise LLMError(f"网络请求失败：{exc}") from exc

        if resp.status_code != 200:
            raise LLMError(
                self._format_http_error(resp), status=resp.status_code
            )

        for line in resp.iter_lines(decode_unicode=True):
            if not line or not line.startswith("data:"):
                continue
            data_str = line[len("data:"):].strip()
            if data_str == "[DONE]":
                break
            try:
                chunk = json.loads(data_str)
            except json.JSONDecodeError:
                continue
            delta = (
                chunk.get("choices", [{}])[0].get("delta", {})
            )
            content = delta.get("content")
            if content:
                yield content

    @staticmethod
    def _format_http_error(resp: requests.Response) -> str:
        """把 HTTP 错误响应格式化为可读信息。"""
        try:
            body = resp.json()
            msg = body.get("error", {}).get("message", str(body))
        except (ValueError, AttributeError):
            msg = resp.text[:200]
        return f"LLM 服务返回 {resp.status_code}：{msg}"
