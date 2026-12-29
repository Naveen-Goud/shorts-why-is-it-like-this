import datetime as dt
from . import config

def upcoming_slots(now):
    """Publish times (UTC) on every GAP_DAYS-th day from ANCHOR_DATE, within the lookahead window."""
    day = dt.date.fromisoformat(config.ANCHOR_DATE)
    out = []
    while True:
        t = dt.datetime.combine(day, dt.time(config.PUBLISH_HOUR), config.TZ).astimezone(dt.timezone.utc)
        if t > now + dt.timedelta(days=config.LOOKAHEAD_DAYS):
            return out
        if t > now + dt.timedelta(minutes=30):
            out.append(t.strftime("%Y-%m-%dT%H:%M:%SZ"))
        day += dt.timedelta(days=config.GAP_DAYS)

def plan(items, now):
    """Pairs queued episodes (oldest first) with empty slots."""
    queued = [m for m in items if m["status"] == "queued"]
    pairs = []
    for slot in upcoming_slots(now):
        taken = sum(m.get("publish_at") == slot and m["status"] in ("uploading", "scheduled") for m in items)
        for _ in range(config.VIDEOS_PER_SLOT - taken):
            if queued:
                pairs.append((queued.pop(0), slot))
    return pairs
