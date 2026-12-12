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


def by_type(result: MatchResult, markers: list[tuple[float, str]], n_events: int
            ) -> dict[str, dict[str, float | int | None]]:
    """Split a match result by the pillion's marker type (pothole, speed_breaker, other).

    Per type: markers, tp (markers of that type the phone found), fn, recall, and
    `share_of_events` = tp / all detected events. For a pothole-only target, the shares of
    speed_breaker and other, plus "unmarked" (events with no tap), are the false positives
    split by type. Markers with the same time stamp are matched in input order.
    """
    left: dict[float, list[str]] = {}
    for t, typ in markers:
        left.setdefault(t, []).append(typ)
    found: dict[str, int] = dict.fromkeys(config.MARKER_TYPES, 0)
    for marker_t, _ in result.pairs:
        found[left[marker_t].pop(0)] += 1
    out: dict[str, dict[str, float | int | None]] = {}
    for typ in config.MARKER_TYPES:
        n = sum(1 for _, x in markers if x == typ)
        tp = found[typ]
        out[typ] = {"markers": n, "tp": tp, "fn": n - tp, "recall": tp / n if n else None,
                    "share_of_events": tp / n_events if n_events else None}
    out["unmarked"] = {"markers": 0, "tp": 0, "fn": 0, "recall": None,
                       "share_of_events": result.fp / n_events if n_events else None}
    return out
