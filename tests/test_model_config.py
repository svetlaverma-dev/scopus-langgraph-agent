import os

import pytest

from langchain_openai import ChatOpenAI
from agent.graph import disable_tracing_outside_demo_mode, make_model, model_name

def test_tracing_forced_off_outside_demo_mode(monkeypatch):
    monkeypatch.delenv("DEMO_MODE", raising=False)
    monkeypatch.setenv("LANGSMITH_TRACING", "true")
    disable_tracing_outside_demo_mode()
    assert os.environ["LANGSMITH_TRACING"] == "false"


def test_tracing_allowed_in_demo_mode(monkeypatch):
    monkeypatch.setenv("DEMO_MODE", "1")
    monkeypatch.setenv("LANGSMITH_TRACING", "true")
    disable_tracing_outside_demo_mode()
    assert os.environ["LANGSMITH_TRACING"] == "true"


def test_default_model_is_sonnet(monkeypatch):
    monkeypatch.delenv("MODEL", raising=False)
    assert model_name() == "anthropic:claude-sonnet-5-5"

def test_empty_model_variable_uses_default(monkeypatch):
    monkeypatch.setenv("MODEL", "")
    assert model_name() == "anthropic:claude-sonnet-5-5"

def test_model_variable_overrides_default(monkeypatch):
    monkeypatch.setenv("MODEL", "anthropic:claude-haiku-5-5")
    assert model_name() == "anthropic:claude-haiku-5-5"

def test_openai_provider_makes_openai_model(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")  # fake key: no API call is made
    model = make_model("openai:gpt-test")
    assert isinstance(model, ChatOpenAI)
    assert model.model_name == "gpt-test"

def test_unknown_provider_is_rejected():
    with pytest.raises(ValueError, match="Unknown model provider"):
        make_model("gemini:some-model")

