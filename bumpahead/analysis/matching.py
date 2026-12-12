"""Match detected bump events to pillion MARK taps (the ground truth for E1 and calibration)."""

from __future__ import annotations

from dataclasses import dataclass

from bumpahead import config


@dataclass
class MatchResult:
    """Counts from one-to-one matching of events to markers."""

    tp: int
    fp: int
    fn: int
    pairs: list[tuple[float, float]]  # (marker_t, event_t)

    @property
    def precision(self) -> float | None:
        n = self.tp + self.fp
        return self.tp / n if n else None

    @property
    def recall(self) -> float | None:
        n = self.tp + self.fn
        return self.tp / n if n else None

    @property
    def f1(self) -> float | None:
        p, r = self.precision, self.recall
        if p is None or r is None or p + r == 0:
            return None if p is None or r is None else 0.0
        return 2 * p * r / (p + r)


def match_events(
    event_times: list[float], marker_times: list[float], window_s: float = config.MARKER_MATCH_S
) -> MatchResult:
    """Pair each marker with the nearest unused event within ±window_s.

    Markers are taken in time order, so one event can never count for two markers.
    Unpaired events are false positives; unpaired markers are misses.
    """
    events = sorted(event_times)
    used = [False] * len(events)
    pairs: list[tuple[float, float]] = []
    for m in sorted(marker_times):
        best, best_d = None, window_s
        for i, e in enumerate(events):
            if used[i]:
                continue
            d = abs(e - m)
            if d <= best_d:
                best, best_d = i, d
        if best is not None:
            used[best] = True
            pairs.append((m, events[best]))
    tp = len(pairs)
    return MatchResult(tp=tp, fp=len(events) - tp, fn=len(marker_times) - tp, pairs=pairs)
