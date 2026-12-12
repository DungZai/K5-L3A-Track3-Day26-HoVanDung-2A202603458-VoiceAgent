"""Observer Pipecat đo độ trễ phản hồi (latency) tự động từng lượt hỏi đáp."""

from __future__ import annotations

import time
from collections.abc import Callable

from loguru import logger
from pipecat.frames.frames import BotStartedSpeakingFrame, UserStoppedSpeakingFrame
from pipecat.observers.base_observer import BaseObserver, FramePushed

from .transcript import TranscriptLogger


class LatencyObserver(BaseObserver):
    """Ghi latency mỗi lượt (từ lúc user ngừng nói đến lúc bot bắt đầu nói) vào JSONL."""

    def __init__(
        self,
        transcript: TranscriptLogger,
        *,
        clock: Callable[[], float] = time.monotonic,
        wall_clock: Callable[[], float] = time.time,
    ) -> None:
        super().__init__(observe_every_push=False)
        self._transcript = transcript
        self._clock = clock
        self._wall_clock = wall_clock
        self._user_stopped_mono: float | None = None
        self._user_stopped_ts: float | None = None

    async def on_push_frame(self, data: FramePushed) -> None:
        if not data.first_push:
            return
        frame = data.frame
        if isinstance(frame, UserStoppedSpeakingFrame):
            self._user_stopped_mono = self._clock()
            self._user_stopped_ts = round(self._wall_clock(), 3)
        elif isinstance(frame, BotStartedSpeakingFrame) and self._user_stopped_mono is not None:
            latency_secs = round(max(0.0, self._clock() - self._user_stopped_mono), 3)
            bot_started_ts = round(self._wall_clock(), 3)
            self._transcript.write_event(
                "latency",
                user_stopped_ts=self._user_stopped_ts,
                bot_started_ts=bot_started_ts,
                latency_secs=latency_secs,
            )
            logger.info("Turn latency: {:.3f}s", latency_secs)
            self._user_stopped_mono = None
            self._user_stopped_ts = None
