"""Which days get a post: every N days, plus daily posting in special periods (e.g. the festive season)."""
from datetime import date


def daily_period(d: date, cfg):
    """The daily-posting period that contains d (a dict from config), or None."""
    for p in cfg["schedule"].get("daily_periods") or []:
        if date.fromisoformat(str(p["from"])) <= d <= date.fromisoformat(str(p["to"])):
            return p
    return None


def is_festive(d: date, cfg) -> bool:
    p = daily_period(d, cfg)
    return bool(p and p.get("festive"))


def is_posting_day(d: date, cfg) -> bool:
    if daily_period(d, cfg):
        return True
    start = date.fromisoformat(str(cfg["schedule"]["start_date"]))
    every = int(cfg["schedule"].get("every_n_days", 2))
    return (d - start).days % every == 0
