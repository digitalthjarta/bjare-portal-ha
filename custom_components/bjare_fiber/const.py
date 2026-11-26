"""Constants for Bjäre Fiber Säsong."""

from datetime import timedelta

DOMAIN = "bjare_fiber"

CONF_DEFAULT_DAYS = "default_days"
DEFAULT_DAYS = 30
MIN_DAYS = 1
MAX_DAYS = 365

SCAN_INTERVAL = timedelta(minutes=10)
