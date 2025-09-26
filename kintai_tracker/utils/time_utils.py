from datetime import time


def round_down_to_minute(t: time) -> time:
    """
    時刻を分単位に切り捨てる
    例: 14:23:47 → 14:23:00
    """
    return time(t.hour, t.minute)
