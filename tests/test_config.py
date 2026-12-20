"""配置加载的单元测试。"""
import os

from ai_code_reviewer.config import PROVIDER_PRESETS, load_config


def test_load_config_defaults():
    cfg = load_config(provider="deepseek")
    assert cfg.provider == "deepseek"
    assert cfg.resolved_base_url() == "https://api.deepseek.com/v1"
    assert cfg.resolved_model() == "deepseek-flash"


def test_load_config_custom_base_url():
    cfg = load_config(provider="deepseek", base_url="https://example.com/v1", model="m1")
    assert cfg.resolved_base_url() == "https://example.com/v1"
    assert cfg.resolved_model() == "m1"


def test_load_config_env_api_key(monkeypatch):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "sk-test")
    cfg = load_config(provider="deepseek")
    assert cfg.api_key == "sk-test"


def test_provider_presets_complete():
    for name, preset in PROVIDER_PRESETS.items():
        assert preset["base_url"].startswith("http")
        assert "default_model" in preset
