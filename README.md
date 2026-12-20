# AI Code Reviewer

AI 驱动的代码审查 CLI 工具：对 **Git diff** 或**单个代码文件**调用大模型，自动发现潜在缺陷并给出结构化修复建议。

> 一句话：`ai-review` 帮你把"人肉 code review"变成一句命令。

## ✨ 特性

- 🎯 **零配置开箱即用**：默认接 DeepSeek，也支持 OpenAI / 通义千问 / 本地 Ollama 等任意 OpenAI 兼容接口
- 📦 **轻量无依赖负担**：仅依赖 `requests`，不引入重型 SDK
- 🎨 **结构化输出**：错误 / 警告 / 提示三级分类，标注文件与行号，附修复建议与代码示例
- 🔌 **多 provider 可配置**：配置文件、环境变量、命令行参数三级优先级
- 📤 **JSON 导出**：`--json` 输出机器可读结果，便于接入 CI / Git Hook

## 🚀 快速开始

```bash
# 1. 安装（开发模式）
pip install -e .

# 2. 配置 API 密钥（以 DeepSeek 为例）
export DEEPSEEK_API_KEY="sk-xxx"      # Linux/macOS
set DEEPSEEK_API_KEY=sk-xxx           # Windows

# 3. 审查当前 git 工作区的改动
ai-review

# 4. 审查指定文件
ai-review --file src/main.py

# 5. 审查已暂存（git add）的改动
ai-review --staged

# 6. 切换 provider / 模型
ai-review --provider openai --model gpt-4o-mini
ai-review --provider ollama          # 本地模型
```

## 📋 使用示例

```bash
$ ai-review --file demo.py
正在使用 deepseek / deepseek-flash 进行代码审查...
🔍 代码审查完成：共 3 个问题（1 个错误，2 个警告）

1. [错误] 除零风险  (demo.py，第 8 行)
   当 b 为 0 时发生 ZeroDivisionError，未做边界校验。
   建议：增加分母非零校验，或抛出明确的业务异常。
      if b == 0:
          raise ValueError("除数不能为 0")
```

## ⚙️ 配置

支持三种配置方式（优先级从高到低）：**命令行参数 > 环境变量 > 配置文件**。

### 配置文件（`ai-review.json`）

放在当前目录或用户主目录：

```json
{
  "provider": "deepseek",
  "model": "deepseek-flash",
  "temperature": 0.2,
  "max_tokens": 4096,
  "ignore_patterns": ["*.lock", "package-lock.json"]
}
```

### 内置 provider 预设

| provider    | 接口地址                                            | 默认模型      | 密钥环境变量      |
|-------------|-----------------------------------------------------|---------------|-------------------|
| `deepseek`  | `https://api.deepseek.com/v1`                        | `deepseek-flash` | `DEEPSEEK_API_KEY` |
| `openai`    | `https://api.openai.com/v1`                          | `gpt-4o-mini` | `OPENAI_API_KEY`   |
| `dashscope` | `https://dashscope.aliyuncs.com/compatible-mode/v1`   | `qwen-plus`   | `DASHSCOPE_API_KEY`|
| `ollama`    | `http://localhost:11434/v1`                          | `llama3.1`    | （无需密钥）        |

任意 OpenAI 兼容服务可用 `--base-url` 自定义接入：

```bash
ai-review --base-url https://your-endpoint/v1 --api-key sk-xxx --model your-model
```

## 🧰 完整参数

| 参数 | 说明 |
|------|------|
| `--file/-f PATH` | 审查指定文件 |
| `--diff/-d TEXT` | 审查一段 diff 文本 |
| `--staged/-s` | 只审查已暂存改动 |
| `--provider/-p` | 模型服务商 |
| `--api-key` | API 密钥 |
| `--base-url` | 自定义接口地址 |
| `--model/-m` | 模型名称 |
| `--temperature` | 采样温度 |
| `--max-tokens` | 最大输出 token |
| `--json` | JSON 格式输出 |
| `--summary-only` | 只输出统计摘要 |
| `--output/-o PATH` | 结果写入文件 |
| `--language/-l` | 语言提示（python/go/rust…） |
| `--no-color` | 禁用彩色输出 |

## 🗂 项目结构

```
ai-code-reviewer/
├── ai_code_reviewer/
│   ├── __init__.py      # 包入口
│   ├── cli.py           # 命令行入口
│   ├── config.py        # 多 provider 配置加载
│   ├── llm.py           # OpenAI 兼容 LLM 客户端（流式/非流式）
│   ├── git_utils.py     # 获取 git diff / 读取文件
│   ├── review.py        # prompt 构建与结果解析
│   └── output.py        # 终端 / JSON 输出
├── pyproject.toml
├── README.md
└── demo.py              # 演示用的待审查示例
```

## 🔒 安全说明

- API 密钥只从命令行参数或环境变量读取，**不写入代码、不写入日志**。
- 模型输出为不可信内容，仅作为参考展示，**不会被执行**。

## 📄 License

MIT
