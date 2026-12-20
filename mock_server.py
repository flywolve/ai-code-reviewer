"""本地 mock OpenAI 兼容服务，用于离线验证 ai-review 的完整调用链路。

启动后可作为 --base-url 指向的假 LLM 服务，返回固定的审查结果 JSON。
用法: python mock_server.py  (默认监听 127.0.0.1:8000)
"""
import json
from http.server import BaseHTTPRequestHandler, HTTPServer

MOCK_RESPONSE = [
    {
        "severity": "error",
        "file": "demo.py",
        "line": 5,
        "title": "除零风险",
        "description": "divide 函数未校验分母，b=0 时抛出 ZeroDivisionError。",
        "suggestion": "增加分母非零校验或抛出明确异常。",
        "code": "if b == 0:\n    raise ValueError('除数不能为 0')",
    },
    {
        "severity": "warning",
        "file": "demo.py",
        "line": 12,
        "title": "SQL 注入风险",
        "description": "使用字符串拼接构造 SQL，存在注入风险。",
        "suggestion": "改用参数化查询。",
        "code": "query = 'SELECT name FROM users WHERE id = %s'\nparams = (user_id,)",
    },
    {
        "severity": "info",
        "file": "demo.py",
        "line": 1,
        "title": "未使用的导入",
        "description": "os 模块被导入但未使用。",
        "suggestion": "删除无用的 import os。",
        "code": "",
    },
]


class Handler(BaseHTTPRequestHandler):
    def _send_json(self, obj, status=200):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if not self.path.endswith("/chat/completions"):
            self._send_json({"error": {"message": "not found"}}, status=404)
            return

        length = int(self.headers.get("Content-Length", 0))
        payload = json.loads(self.rfile.read(length) or b"{}")

        # 非流式
        if not payload.get("stream"):
            self._send_json({
                "choices": [{"message": {"content": json.dumps(MOCK_RESPONSE, ensure_ascii=False)}}]
            })
            return

        # 流式（SSE）
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()

        content = json.dumps(MOCK_RESPONSE, ensure_ascii=False)
        # 分块发送，模拟真实流式
        chunk_size = 8
        self.wfile.write(b"data: " + json.dumps({
            "choices": [{"delta": {"role": "assistant", "content": ""}}]
        }).encode() + b"\n\n")

        for i in range(0, len(content), chunk_size):
            piece = content[i:i + chunk_size]
            frame = {"choices": [{"delta": {"content": piece}}]}
            self.wfile.write(b"data: " + json.dumps(frame).encode("utf-8") + b"\n\n")

        self.wfile.write(b"data: [DONE]\n\n")

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    server = HTTPServer(("127.0.0.1", 8000), Handler)
    print("mock LLM 服务已启动：http://127.0.0.1:8000")
    server.serve_forever()
