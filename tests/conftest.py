"""
Shared fixtures.

By default every test runs with Gemini NOT configured and with the network call replaced
by a function that fails the test if it is ever reached, so the suite is deterministic and
never sends data anywhere. Tests that exercise the Gemini path use ``fake_gemini``, which
swaps in a local fake for ``llm_client._send_to_gemini`` (the single network function).
The opt-in live test (marker ``live``) is the only exception.
"""

from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient

from backend import config, llm_client
from backend.documents import store
from tests.helpers import FAKE_KEY

REAL_SEND_TO_GEMINI = llm_client._send_to_gemini


def _network_disabled(*_args, **_kwargs):
    raise AssertionError("Tests must not call the real Gemini API. Use the fake_gemini fixture.")


@pytest.fixture(autouse=True)
def _isolated_environment(request, monkeypatch):
    store.clear()
    if request.node.get_closest_marker("live") is None:
        monkeypatch.setattr(config, "TRACE_PROVIDER", "gemini")
        monkeypatch.setattr(config, "GEMINI_API_KEY", "")
        monkeypatch.setattr(llm_client, "_send_to_gemini", _network_disabled)
    yield
    store.clear()


class FakeGemini:
    """Stands in for llm_client._send_to_gemini: records prompts, returns canned output."""

    def __init__(self) -> None:
        self.prompts: list[str] = []
        self.response: object = {"items": []}
        self.error: Exception | None = None
        self.delay: float = 0.0

    def __call__(self, prompt: str, n_requirements: int) -> str:
        import time

        self.prompts.append(prompt)
        if self.delay:
            time.sleep(self.delay)
        if self.error is not None:
            raise self.error
        return self.response if isinstance(self.response, str) else json.dumps(self.response)


@pytest.fixture
def fake_gemini(monkeypatch) -> FakeGemini:
    fake = FakeGemini()
    monkeypatch.setattr(config, "GEMINI_API_KEY", FAKE_KEY)
    monkeypatch.setattr(config, "GEMINI_MODEL", "gemini-test-model")
    monkeypatch.setattr(llm_client, "_send_to_gemini", fake)
    return fake


@pytest.fixture
def client() -> TestClient:
    from backend.main import app

    return TestClient(app)
