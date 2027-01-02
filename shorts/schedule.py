import datetime as dt
from . import config

def is_rest_day(day):
    return config.REST_EVERY > 0 and (day - dt.date.fromisoformat(config.REST_DATE)).days % config.REST_EVERY == 0

def upcoming_slots(now):
    """Daily publish times (UTC) between MIN_LEAD_HOURS and LOOKAHEAD_DAYS from now."""
    times = sorted(dt.time.fromisoformat(t.strip()) for t in config.PUBLISH_TIMES.split(","))
    first, last = now + dt.timedelta(hours=config.MIN_LEAD_HOURS), now + dt.timedelta(days=config.LOOKAHEAD_DAYS)
    today = now.astimezone(config.TZ).date()
    out = []
    for n in range(config.LOOKAHEAD_DAYS + 1):
        if is_rest_day(today + dt.timedelta(days=n)):
            continue
        for at in times:
            t = dt.datetime.combine(today + dt.timedelta(days=n), at, config.TZ).astimezone(dt.timezone.utc)
            if first <= t <= last:
                out.append(t.strftime("%Y-%m-%dT%H:%M:%SZ"))
    return out

def plan(items, now):
    """Pairs queued episodes (oldest first) with empty slots, one video per slot."""
    queued = [m for m in items if m["status"] == "queued"]
    taken = {m.get("publish_at") for m in items if m["status"] in ("uploading", "scheduled")}
    free = [s for s in upcoming_slots(now) if s not in taken]
    return list(zip(queued, free))
