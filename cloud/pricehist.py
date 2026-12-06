"""
Half-day price history for a short watch list (profession cooldown items and
their reagents), so the addon can draw a 7-day chart with two points per day.

history["half"][slot][market][item] = [sum of market values, count]
slot = unix time rounded down to 00:00 or 12:00 UTC.

Slots from before this was added have no half-day data; those are filled
from the daily means in history["days"] that the cloud job already keeps.
"""

import datetime as dt

STEP = 12 * 3600
SLOTS = 14  # 7 days

WATCH = [
    14342, 14256,           # Mooncloth, Felcloth
    12360, 12359, 12363,    # Arcanite Bar, Thorium Bar, Arcane Crystal
    15407, 8171, 8150,      # Cured Rugged Hide, Rugged Hide, Deeprock Salt
    15409,                  # Refined Deeprock Salt
]


def slot_of(t):
    t = int(t)
    return t - t % STEP


def record(history, market_id, prices, scanned, keep_slots=SLOTS + 4):
    half = history.setdefault("half", {})
    bucket = half.setdefault(str(slot_of(scanned)), {}).setdefault(str(market_id), {})
    for item in WATCH:
        p = prices.get(item)
        if not p:
            continue
        k = str(item)
        prev = bucket.get(k)
        bucket[k] = [prev[0] + p["market"], prev[1] + 1] if prev else [p["market"], 1]
    cutoff = slot_of(scanned) - keep_slots * STEP
    for s in [s for s in half if int(s) < cutoff]:
        del half[s]


def series(history, market_id, scanned):
    """item id -> (first slot, [value or 0] * SLOTS), last slot = the one holding this scan."""
    last = slot_of(scanned)
    first = last - (SLOTS - 1) * STEP
    half = history.get("half", {})
    days = history.get("days", {})
    out = {}
    for item in WATCH:
        k, vals = str(item), []
        for i in range(SLOTS):
            s = first + i * STEP
            v = 0
            e = half.get(str(s), {}).get(str(market_id), {}).get(k)
            if e:
                v = int(e[0] / e[1])
            else:
                day = dt.datetime.fromtimestamp(s, dt.timezone.utc).date().isoformat()
                d = days.get(day, {}).get(str(market_id), {}).get(k)
                if d:
                    v = int(d[0] / d[1])
            vals.append(v)
        if any(vals):
            out[item] = vals
    return first, out
