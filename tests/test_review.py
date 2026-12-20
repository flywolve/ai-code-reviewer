"""核心逻辑的单元测试，不依赖真实 LLM。"""
import json

from ai_code_reviewer.review import Issue, build_messages, parse_issues


def test_build_messages_has_system_first():
    messages = build_messages("diff", "python")
    assert messages[0]["role"] == "system"
    assert messages[1]["role"] == "user"
    assert "diff" in messages[1]["content"]


def test_parse_issues_valid_json():
    raw = json.dumps([
        {"severity": "error", "file": "a.py", "line": 3,
         "title": "t", "description": "d", "suggestion": "s", "code": "c"},
    ])
    issues = parse_issues(raw)
    assert len(issues) == 1
    it = issues[0]
    assert it.severity == "error"
    assert it.line == 3
    assert it.file == "a.py"


def test_parse_issues_strips_markdown_fence():
    raw = '```json\n[{"severity":"warning","title":"t","description":"d"}]\n```'
    issues = parse_issues(raw)
    assert len(issues) == 1
    assert issues[0].severity == "warning"


def test_parse_issues_invalid_severity_falls_back():
    raw = '[{"severity":"critical","title":"t","description":"d"}]'
    issues = parse_issues(raw)
    assert issues[0].severity == "info"


def test_parse_issues_non_list_returns_empty():
    assert parse_issues('{"not": "a list"}') == []


def test_parse_issues_garbage_returns_info():
    issues = parse_issues("完全不合法 {{{")
    assert len(issues) == 1
    assert issues[0].severity == "info"


def test_issue_to_dict():
    it = Issue(severity="error", title="t", description="d")
    d = it.to_dict()
    assert d["severity"] == "error"
    assert d["line"] is None
