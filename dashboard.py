import json
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

COMMON_PATH = Path(__file__).resolve().parent
DATA_FILE = COMMON_PATH / "data.json"
WEATHER_FILE = COMMON_PATH / "weather.py"


def temp_color(temp):
    if temp >= 38:
        return "bold red"
    if temp >= 30:
        return "bold dark_orange"
    if temp >= 20:
        return "bold yellow"
    return "bold cyan"


def location_now(data):
    tz_name = data.get("timezone")
    if tz_name:
        try:
            from zoneinfo import ZoneInfo

            return datetime.now(ZoneInfo(tz_name)).replace(tzinfo=None)
        except Exception:  # noqa: BLE001, S110
            pass  # fall back to the UTC offset below
    offset = data.get("utc_offset_seconds")
    if offset is not None:
        return datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(
            seconds=offset
        )
    return datetime.now()


def today_key(data):
    return location_now(data).strftime("%Y-%m-%d")


def date_time(date):
    return datetime.strptime(date, "%Y-%m-%d")


def create_file():
    if not DATA_FILE.exists():
        try:
            subprocess.run(
                [sys.executable, WEATHER_FILE],
                cwd=COMMON_PATH,
                check=True,
            )
            return True
        except subprocess.CalledProcessError:
            return False
    return True


def load_data(path=DATA_FILE):
    if create_file():
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    else:
        return {}


def find_index(times, key):
    for idx, time in enumerate(times):
        if time == key:
            return idx
    return None


def find_current_index(hourly, now=None):
    now = now or datetime.now()
    now_key = now.strftime("%Y-%m-%dT%H:00")
    return find_index(hourly["time"], now_key)


def current_from_hourly(data):
    h = data["hourly"]
    i = find_current_index(h, location_now(data))
    if i is None:
        return None

    return {
        "temperature_2m": h["temperature_2m"][i],
        "apparent_temperature": h["apparent_temperature"][i],
        "relative_humidity_2m": h["relative_humidity_2m"][i],
        "weather_code": h["weather_code"][i],
        "wind_speed_10m": h["wind_speed_10m"][i],
        "is_day": h["is_day"][i],
    }


def get_today_temps(data):
    h = data["hourly"]
    today_str = today_key(data)
    return [
        h["temperature_2m"][i]
        for i, t in enumerate(h["time"])
        if t.startswith(today_str)
    ]


def _to_minutes(hhmm):
    hh, mm = map(int, hhmm.split(":"))
    return hh * 60 + mm


def day_position_bar(data, i, width=24):
    d = data["daily"]
    sunrise_min = _to_minutes(d["sunrise"][i].split("T")[1])
    sunset_min = _to_minutes(d["sunset"][i].split("T")[1])
    now = location_now(data)
    now_min = now.hour * 60 + now.minute
    is_day = sunrise_min <= now_min < sunset_min
    now_icon = "[bold #FFF217][/]" if is_day else "[bold #50B1FF]󰽢[/]"

    def pos(m):
        return min(width - 1, max(0, round(m / (24 * 60) * (width - 1))))

    chars = ["[bold]─[/]"] * width
    chars[pos(sunrise_min)] = "[bold]↑[/]"
    chars[pos(sunset_min)] = "[bold]↓[/]"
    chars[pos(now_min)] = now_icon

    return "".join(chars)
