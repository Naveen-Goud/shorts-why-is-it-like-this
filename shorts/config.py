import os
from zoneinfo import ZoneInfo

def env(name, default):
    return os.getenv(name) or default  # unset GitHub variables arrive as ""

LANG = env("CHANNEL_LANG", "en")                     # en | te
TZ = ZoneInfo(env("TIMEZONE", "Asia/Kolkata"))
PUBLISH_HOUR = int(env("PUBLISH_HOUR", "6"))
GAP_DAYS = int(env("GAP_DAYS", "2"))
ANCHOR_DATE = env("ANCHOR_DATE", "2026-12-31")       # first publish date
VIDEOS_PER_SLOT = int(env("VIDEOS_PER_SLOT", "1"))
LOOKAHEAD_DAYS = int(env("LOOKAHEAD_DAYS", "3"))
MAX_QUEUE = int(env("MAX_QUEUE", "0"))               # 0 = no limit
PUBLISH_MODE = env("PUBLISH_MODE", "instant")         # instant | scheduled
MUSIC_VOLUME = float(env("MUSIC_VOLUME", "0.04"))     # 4% of full scale; voice is not changed
MUSIC_DIR = env("MUSIC_DIR", "assets/music")
MODELS = [m for m in [os.getenv("GEMINI_MODEL"), "gemini-3.8-flash", "gemini-helium",
                      "gemini-3.6-flash", "gemini-3.5-flash-lite"] if m]
PROPS = ["train", "milestone", "station", "track", "road", "building", "object"]
