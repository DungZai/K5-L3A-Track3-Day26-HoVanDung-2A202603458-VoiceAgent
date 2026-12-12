"""Unit tests cho đo độ trễ tự động (LatencyObserver + voice-agent latency)."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest
from pipecat.frames.frames import BotStartedSpeakingFrame, UserStoppedSpeakingFrame
from pipecat.observers.base_observer import FramePushed
from pipecat.processors.frame_processor import FrameDirection

from voice_agent.cli import main as cli_main
from voice_agent.latency import expand_paths, extract_latencies, percentile, summarize_latencies
from voice_agent.observers import LatencyObserver
from voice_agent.transcript import TranscriptLogger, read_transcript


def _push(frame, *, first_push: bool = True) -> FramePushed:
    return FramePushed(
        source=MagicMock(),
        destination=MagicMock(),
        frame=frame,
        direction=FrameDirection.DOWNSTREAM,
        timestamp=0,
        first_push=first_push,
    )


async def test_latency_observer_records_turn_and_ignores_greeting_and_duplicates(tmp_path):
    ticks = iter([10.0, 11.45, 20.0, 22.1])
    walls = iter([1000.0, 1001.45, 1010.0, 1012.1])
    transcript = TranscriptLogger("lat1", log_dir=tmp_path)
    obs = LatencyObserver(transcript, clock=lambda: next(ticks), wall_clock=lambda: next(walls))

    # Greeting trước khi user nói -> không ghi latency
    await obs.on_push_frame(_push(BotStartedSpeakingFrame()))
    assert not transcript.path.exists()

    # Lượt 1: 11.45 - 10.0 = 1.45s; bản push lặp (first_push=False) bị bỏ qua
    await obs.on_push_frame(_push(UserStoppedSpeakingFrame()))
    await obs.on_push_frame(_push(UserStoppedSpeakingFrame(), first_push=False))
    await obs.on_push_frame(_push(BotStartedSpeakingFrame()))
    await obs.on_push_frame(_push(BotStartedSpeakingFrame()))  # lặp trong cùng lượt

    # Lượt 2: 22.1 - 20.0 = 2.1s
    await obs.on_push_frame(_push(UserStoppedSpeakingFrame()))
    await obs.on_push_frame(_push(BotStartedSpeakingFrame()))

    rows = read_transcript(transcript.path)
    assert len(rows) == 2
    assert rows[0]["type"] == "latency"
    assert rows[0]["latency_secs"] == pytest.approx(1.45)
    assert rows[1]["latency_secs"] == pytest.approx(2.1)


def test_latency_summary_and_percentile():
    vals = [0.8, 1.0, 1.2, 1.5, 2.0, 2.5, 3.0, 1.1, 1.3, 1.6]
    stats = summarize_latencies(vals)
    assert stats.count == 10
    assert stats.mean == pytest.approx(1.6)
    assert stats.min_val == pytest.approx(0.8)
    assert stats.max_val == pytest.approx(3.0)
    assert stats.p90 == pytest.approx(percentile(vals, 90))
    assert stats.p90 == pytest.approx(2.55)


def test_cli_latency_supports_glob_and_reports_stats(tmp_path, capsys):
    log1 = TranscriptLogger("s1", log_dir=tmp_path)
    log1.write("user", "xin chào")
    log1.write_event("latency", user_stopped_ts=1.0, bot_started_ts=2.2, latency_secs=1.2)
    log2 = TranscriptLogger("s2", log_dir=tmp_path)
    log2.write_event("latency", user_stopped_ts=10.0, bot_started_ts=12.4, latency_secs=2.4)

    pattern = str(tmp_path / "transcript-*.jsonl")
    assert len(expand_paths([pattern])) == 2
    assert extract_latencies(expand_paths([pattern])) == [1.2, 2.4]

    rc = cli_main(["latency", pattern])
    out = capsys.readouterr().out
    assert rc == 0
    assert "Turns: 2" in out
    assert "Mean : 1.800s" in out
    assert "p90  : 2.280s" in out


def test_cli_latency_fails_when_no_records(tmp_path, capsys):
    empty = TranscriptLogger("empty", log_dir=tmp_path)
    empty.write("user", "chỉ có text")
    rc = cli_main(["latency", str(empty.path)])
    assert rc == 1
