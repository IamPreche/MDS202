import json

import pytest
import requests

from permits import acquire


class FakeResponse:
    def __init__(self, status, data=None):
        self.status_code = status
        self._data = data

    def json(self):
        return self._data

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"{self.status_code} error")


def fake_api(pages, statuses=None):
    """Returns a fake requests.post that serves the given pages (and optional status codes first)."""
    statuses = list(statuses or [])
    calls = []

    def post(url, json=None, headers=None, timeout=None):
        calls.append(json["page"]["pageNumber"])
        if statuses:
            return FakeResponse(statuses.pop(0))
        page = json["page"]["pageNumber"]
        return FakeResponse(200, pages[page - 1] if page <= len(pages) else [])
    return post, calls


def test_paging_stops_on_short_last_page():
    post, calls = fake_api([[{"a": 1}, {"a": 2}], [{"a": 3}]])
    records = acquire.fetch_all("x", "SELECT *", "token", size=2, post=post, sleep=lambda s: None)
    assert len(records) == 3 and calls == [1, 2]


def test_paging_stops_on_empty_page():
    post, calls = fake_api([[{"a": 1}, {"a": 2}]])
    records = acquire.fetch_all("x", "SELECT *", "token", size=2, post=post, sleep=lambda s: None)
    assert len(records) == 2 and calls == [1, 2]


def test_throttling_waits_and_retries():
    waits = []
    post, _ = fake_api([[{"a": 1}]], statuses=[429, 429])
    data = acquire.fetch_page("url", "q", 1, {}, post=post, sleep=waits.append)
    assert data == [{"a": 1}] and waits == [5, 10]          # back-off: 5 s, then 10 s


def test_error_status_stops():
    post, _ = fake_api([], statuses=[404])
    with pytest.raises(requests.HTTPError):
        acquire.fetch_page("url", "q", 1, {}, post=post, sleep=lambda s: None)


def test_missing_token(monkeypatch):
    monkeypatch.delenv("SEATTLE_APP_TOKEN", raising=False)
    with pytest.raises(RuntimeError):
        acquire.get_token()


def test_missing_field_stops(tmp_path):
    path = tmp_path / "land_use_permits_2026-11-16.json"
    path.write_text(json.dumps([{"permitnum": "1"}]))
    with pytest.raises(ValueError, match="missing fields"):
        acquire.load_snapshot(path, {"permitnum", "applieddate"})


def test_snapshot_reused_without_api(tmp_path):
    saved = tmp_path / "land_use_permits_2026-11-16.json"
    saved.write_text("[]")
    # no token and no network needed: the saved snapshot is used
    assert acquire.get_snapshot("x", "q", "land_use_permits_", folder=tmp_path) == saved
    assert acquire.snapshot_date(saved) == "2026-11-16"
