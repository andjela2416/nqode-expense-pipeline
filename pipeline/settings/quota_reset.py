from datetime import time
from zoneinfo import ZoneInfo

QUOTA_RESET_TIMEZONE = ZoneInfo("America/Los_Angeles")
QUOTA_RESET_TIME = time(hour=0, minute=0)
