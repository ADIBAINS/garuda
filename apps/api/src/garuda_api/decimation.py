"""Largest-Triangle-Three-Buckets chart decimation."""

from __future__ import annotations

from collections.abc import Callable, Sequence


def lttb[T](
    items: Sequence[T], max_points: int, x: Callable[[T], float], y: Callable[[T], float]
) -> list[T]:
    """Return at most max_points while preserving first and last endpoints."""
    if max_points < 2:
        raise ValueError("max_points must be at least two")
    if len(items) <= max_points:
        return list(items)
    if max_points == 2:
        return [items[0], items[-1]]
    sampled = [items[0]]
    bucket = (len(items) - 2) / (max_points - 2)
    anchor = 0
    for index in range(max_points - 2):
        avg_start = int((index + 1) * bucket) + 1
        avg_end = min(int((index + 2) * bucket) + 1, len(items))
        avg_range = items[avg_start:avg_end] or items[-1:]
        avg_x = sum(x(point) for point in avg_range) / len(avg_range)
        avg_y = sum(y(point) for point in avg_range) / len(avg_range)
        start = int(index * bucket) + 1
        end = min(int((index + 1) * bucket) + 1, len(items) - 1)
        ax, ay = x(items[anchor]), y(items[anchor])
        area, selected = -1.0, start
        for candidate in range(start, max(start + 1, end)):
            value = abs(
                (ax - avg_x) * (y(items[candidate]) - ay)
                - (ax - x(items[candidate])) * (avg_y - ay)
            )
            if value > area:
                area, selected = value, candidate
        sampled.append(items[selected])
        anchor = selected
    sampled.append(items[-1])
    return sampled
