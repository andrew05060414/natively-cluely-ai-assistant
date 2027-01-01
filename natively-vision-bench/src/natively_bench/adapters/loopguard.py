"""Degenerate-repetition guard shared by generative adapters.

Stops generation when the tail of the output is an exact repetition of a short unit
(period 1..200 chars repeated to cover >= 400 chars, at least 4 repeats) or when the last 16
non-empty lines are identical. Recorded as stop_reason='repetition_loop' (counted as a
failure mode in reports). A real screen can contain repeated lines (e.g. a column of '}' or
identical log lines), so thresholds are deliberately conservative; disable with params
loop_guard=false.
"""
from __future__ import annotations


def is_looping(text: str) -> bool:
    if len(text) < 400:
        return False
    tail = text[-1200:]
    if len(text) >= 600 and not text[-600:].strip():
        return True  # whitespace run (tabs/spaces/newlines) of 600+ chars
    for p in range(1, 201):
        unit = tail[-p:]
        reps = max(4, -(-400 // p))
        if reps * p > len(tail):
            break
        if tail.endswith(unit * reps):
            if unit.strip() == "":
                continue
            return True
    lines = [l for l in text[-4000:].split("\n") if l.strip()]
    if len(lines) >= 16 and len(set(lines[-16:])) == 1 and len(lines[-1].strip()) > 1:
        return True
    return False
