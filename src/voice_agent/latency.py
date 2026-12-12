"""Thống kê độ trễ (latency) từ các file transcript JSONL (thuần Python, không import Pipecat)."""

from __future__ import annotations

import glob
import math
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from .transcript import read_transcript


@dataclass(frozen=True)
class LatencySummary:
    count: int
    mean: float
    p50: float
    p90: float
    min_val: float
    max_val: float


def expand_paths(patterns: Sequence[str | Path]) -> list[Path]:
    """Mở rộng glob pattern (cần thiết trên Windows PowerShell vì shell không tự expand)."""
    resolved: list[Path] = []
    seen: set[Path] = set()
    for raw in patterns:
        text = str(raw)
        matches = sorted(glob.glob(text)) if any(ch in text for ch in "*?[") else [text]
        for item in matches:
            path = Path(item)
            if path.is_file() and path not in seen:
                seen.add(path)
                resolved.append(path)
    return resolved


def extract_latencies(paths: Sequence[Path]) -> list[float]:
    """Đọc toàn bộ bản ghi latency (giây) từ danh sách file transcript JSONL."""
    values: list[float] = []
    for path in paths:
        for row in read_transcript(path):
            if row.get("type") == "latency" and "latency_secs" in row:
                values.append(float(row["latency_secs"]))
    return values


def percentile(values: Sequence[float], q: float) -> float:
    """Tính phân vị q (0..100) theo nội suy tuyến tính."""
    if not values:
        raise ValueError("Danh sách rỗng")
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    pos = (len(ordered) - 1) * (q / 100.0)
    lo = math.floor(pos)
    hi = math.ceil(pos)
    if lo == hi:
        return ordered[lo]
    return ordered[lo] + (ordered[hi] - ordered[lo]) * (pos - lo)


def summarize_latencies(values: Sequence[float]) -> LatencySummary:
    if not values:
        raise ValueError("Không có bản ghi latency nào")
    ordered = sorted(values)
    return LatencySummary(
        count=len(ordered),
        mean=sum(ordered) / len(ordered),
        p50=percentile(ordered, 50),
        p90=percentile(ordered, 90),
        min_val=ordered[0],
        max_val=ordered[-1],
    )
