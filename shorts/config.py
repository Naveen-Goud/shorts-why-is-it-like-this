import os
from zoneinfo import ZoneInfo

def env(name, default):
    return os.getenv(name) or default  # unset GitHub variables arrive as ""

LANG = env("CHANNEL_LANG", "en")                     # en | te
TZ = ZoneInfo(env("TIMEZONE", "Asia/Kolkata"))
PUBLISH_TIMES = env("PUBLISH_TIMES", "06:00,16:00")  # daily, in TIMEZONE
MIN_LEAD_HOURS = int(env("MIN_LEAD_HOURS", "24"))    # review time between upload and publish
LOOKAHEAD_DAYS = int(env("LOOKAHEAD_DAYS", "4"))     # how far ahead slots are filled
REST_DATE = env("REST_DATE", "2027-01-04")          # nothing publishes on this day
REST_EVERY = int(env("REST_EVERY", "3"))             # ...or on every Nth day around it; 0 = no days off
MAX_QUEUE = int(env("MAX_QUEUE", "4"))               # videos waiting for a slot; 0 = no limit
MENTIONS = env("MENTIONS", "")                       # your own or collaborators' @handles
BASE_TAGS = ["why is it like this", "facts", "india facts", "amazing facts", "everyday mysteries", "shorts"]
BASE_HASHTAGS = ["#shorts", "#facts", "#india"]
MODELS = [m for m in [os.getenv("GEMINI_MODEL"), "gemini-3.8-flash", "gemini-helium",
                      "gemini-3.6-flash", "gemini-3.5-flash-lite"] if m]
PROPS = ["train", "milestone", "station", "track", "road", "building", "object"]
