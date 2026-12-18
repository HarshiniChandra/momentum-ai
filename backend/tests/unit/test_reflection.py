import json
from typing import Any

import pytest

from momentum.domain.models import WeeklySummary
from momentum.domain.weekly import weekly_summary
from momentum.reflection.live import LiveProvider
from momentum.reflection.offline import OfflineProvider

from .helpers import MON, WALK, WEEK, day

PRIVATE = "my secret journal line"


@pytest.fixture
def summary() -> WeeklySummary:
    from dataclasses import replace

    entries = [replace(e, journal=PRIVATE) for e in WEEK]
    return weekly_summary(WALK, entries, MON, today=day(7))


def reply(**overrides: Any) -> str:
    body = {
        "text": "You showed up 4 of 5 days.",
        "completed": 4,
        "scheduled": 5,
        "total_minutes": 50,
    }
    return json.dumps(body | overrides)


def live(response: str | Exception, sent: list[dict[str, Any]] | None = None) -> LiveProvider:
    def send(request: dict[str, Any]) -> str:
        if sent is not None:
            sent.append(request)
        if isinstance(response, Exception):
            raise response
        return response

    return LiveProvider(send, model="stub-model")


def test_offline_describes_the_thursday_return(summary: WeeklySummary) -> None:
    r = OfflineProvider().reflect(summary)
    assert r.mode == "offline-deterministic" and r.fallback_reason is None
    assert "4 of 5" in r.text and "50 minutes" in r.text
    assert "came back on Thursday" in r.text


def test_valid_reply_is_live(summary: WeeklySummary) -> None:
    r = live(reply()).reflect(summary)
    assert (r.mode, r.text) == ("live", "You showed up 4 of 5 days.")


@pytest.mark.parametrize(
    "response",
    [
        "not json",
        reply(completed=5),
        reply(text="A perfect 5/5 week!"),
        reply(text="You moved for 500 minutes."),
        reply(diagnosis="overtraining"),
        TimeoutError("slow"),
    ],
    ids=["malformed", "wrong-field", "wrong-fraction", "wrong-minutes", "unsupported", "timeout"],
)
def test_bad_replies_fall_back_visibly(summary: WeeklySummary, response: str | Exception) -> None:
    r = live(response).reflect(summary)
    assert r.mode == "offline-deterministic"
    assert r.fallback_reason


def test_request_holds_aggregates_only(summary: WeeklySummary) -> None:
    sent: list[dict[str, Any]] = []
    live(reply(), sent).reflect(summary)
    wire = json.dumps(sent[0])
    assert PRIVATE not in wire and "Walk" not in wire
    data = json.loads(sent[0]["messages"][0]["content"])
    assert set(data) == {"completed", "scheduled", "total_minutes", "days"}


def test_oversized_request_is_never_sent(summary: WeeklySummary) -> None:
    sent: list[dict[str, Any]] = []
    provider = live(reply(), sent)
    provider.max_bytes = 10
    assert provider.reflect(summary).fallback_reason
    assert sent == []
