import os
from types import SimpleNamespace

import pytest

from price_scraping import send_price_drop_notification


def test_send_notification_calls_requests_post(monkeypatch):
    # Arrange
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "TESTTOKEN")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "12345")

    called = {}

    def fake_post(url, data=None, timeout=None):
        called['url'] = url
        called['data'] = data
        called['timeout'] = timeout

        class FakeResp:
            status_code = 200

            def json(self):
                return {"ok": True}

            @property
            def text(self):
                return "{\"ok\":true}"

        return FakeResp()

    # Patch requests.post used inside the function
    monkeypatch.setattr("requests.post", fake_post, raising=False)

    drops = [{"store": "TestStore", "prev": 100.0, "curr": 90.0, "raw": "90 €", "url": "https://example.com"}]

    # Act
    send_price_drop_notification(drops)

    # Assert
    assert 'url' in called
    assert 'TESTTOKEN' in called['url']
    assert called['data']["chat_id"] == "12345"
    assert "TestStore" in called['data']["text"]


def test_missing_env_skips_and_prints(capsys, monkeypatch):
    # Ensure env vars are not set
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    monkeypatch.delenv("TELEGRAM_CHAT_ID", raising=False)

    drops = [{"store": "TestStore", "prev": 100.0, "curr": 90.0, "raw": "90 €", "url": "https://example.com"}]

    send_price_drop_notification(drops)

    captured = capsys.readouterr()
    assert "TELEGRAM_BOT_TOKEN and/or TELEGRAM_CHAT_ID not set" in captured.out
