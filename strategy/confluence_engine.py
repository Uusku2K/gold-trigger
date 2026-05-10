"""Candidate confluence merging."""

from __future__ import annotations

from collections import defaultdict

from strategy.models import SignalCandidate


def merge_confluence(candidates: list[SignalCandidate]) -> list[SignalCandidate]:
    if not candidates:
        return []
    grouped: dict[str, list[SignalCandidate]] = defaultdict(list)
    for c in candidates:
        grouped[c.direction].append(c)

    merged: list[SignalCandidate] = []
    for direction, items in grouped.items():
        best = sorted(items, key=lambda x: (x.score, x.rr), reverse=True)[0]
        reasons: set[str] = set()
        tags: set[str] = set()
        sources: list[str] = []
        conf = best.confidence
        for i in items:
            reasons.update(i.reasons)
            tags.update(i.setup_tags)
            sources.append(i.source)
        extra = max(0, len(items) - 1)
        best.confidence = min(100, conf + extra * 8)
        best.reasons = sorted(reasons)
        best.setup_tags = sorted(tags)
        best.reasons.append(f"{len(items)} sources aligned: {', '.join(sorted(set(sources)))}")
        merged.append(best)
    return merged
