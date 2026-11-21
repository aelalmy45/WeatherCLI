from rich import box
from rich.align import Align
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from dashboard import (
    current_from_hourly,
    date_time,
    day_position_bar,
    find_current_index,
    find_index,
    get_today_temps,
    load_data,
    location_now,
    temp_color,
    today_key,
)

console = Console(record=True)


WEATHER_ICONS = {
    0: ("[yellow bold]󰖨[/]", "Clear sky"),
    1: ("[bold #C0EFFA][/]", "Mainly clear"),
    2: ("[bold #C0EFFA][/]", "Partly cloudy"),
    3: ("[white bold]󰖐[/]", "Overcast"),
    45: ("[grey62 bold]󰖑[/]", "Fog"),
    48: ("[grey62 bold]󰖑[/]", "Rime fog"),
    51: ("[blue]󰖗[/]", "Light drizzle"),
    53: ("[blue bold]󰖗[/]", "Moderate drizzle"),
    55: ("[blue bold]󰖖[/]", "Dense drizzle"),
    61: ("[blue]󰖗[/]", "Slight rain"),
    63: ("[blue bold]󰖖[/]", "Moderate rain"),
    65: ("[bold dodger_blue2]󰖖[/]", "Heavy rain"),
    71: ("[cyan]󰖘[/]", "Slight snow"),
    73: ("[cyan bold]󰖘[/]", "Moderate snow"),
    75: ("[bold white]󰖘[/]", "Heavy snow"),
    80: ("[blue]󰖗[/]", "Slight rain showers"),
    81: ("[blue bold]󰖖[/]", "Moderate rain showers"),
    82: ("[bold dodger_blue2]󰖖[/]", "Violent rain showers"),
    95: ("[yellow bold]󰖓[/]", "Thunderstorm"),
    96: ("[bold magenta]󰖒[/]", "Thunderstorm + hail"),
    99: ("[bold red]󰖓[/]", "Severe thunderstorm"),
}

# Clear/cloudy codes get a moon instead of a sun at night.
NIGHT_OVERRIDE = {0: "[blue bold][/]", 1: "[blue bold][/]"}


SPARK_BLOCKS = "▁▂▃▄▅▆▇█"


def get_icon(code, is_day=1):
    icon, desc = WEATHER_ICONS.get(code, ("❓", "Unknown"))
    if is_day == 0 and code in NIGHT_OVERRIDE:
        icon = NIGHT_OVERRIDE[code]
    return icon, desc


def bar(value, max_value, width=12, filled_char="█", empty_char="░"):
    """A simple horizontal gauge: value/max_value drawn as filled blocks."""
    ratio = max(0.0, min(1.0, value / max_value)) if max_value else 0.0
    filled = round(ratio * width)
    return f"[#AFF233]{filled_char * filled}[/]{empty_char * (width - filled)}"


def sparkline(values):
    """Turn a list of numbers into a one-line unicode bar graph."""
    if not values:
        return ""
    lo, hi = min(values), max(values)
    if hi == lo:
        return SPARK_BLOCKS[0] * len(values)
    span = hi - lo
    chars = "".join(
        SPARK_BLOCKS[round((v - lo) / span * (len(SPARK_BLOCKS) - 1))] for v in values
    )
    return f"[#AFF233]{chars}[/]"


def current_panel(data):
    c = current_from_hourly(data)
    if c is None:
        return None

    icon, desc = get_icon(c["weather_code"], c["is_day"])
    color = temp_color(c["temperature_2m"])

    humidity_bar = bar(c["relative_humidity_2m"], 100)
    wind_bar = bar(c["wind_speed_10m"], 60)
    date_fetch = data["last_updated"].split("T")

    title = "[bold cyan][/]  Current Weather"
    if data.get("location"):
        title += f" - {data['location']}"

    body = (
        f"[{color}]{c['temperature_2m']}°C[/{color}]  {icon}  {desc}\n"
        f"Feels like: {c['apparent_temperature']}°C\n\n"
        f"[blue bold][/] Humidity  {humidity_bar}  {c['relative_humidity_2m']}%\n"
        f"[white bold][/]  Wind     {wind_bar}  {c['wind_speed_10m']} km/h"
    )
    return Panel(
        Align.left(body),
        title=title,
        subtitle=f"Data fetched: {' | '.join(date_fetch)}",
        border_style="cyan",
        box=box.ROUNDED,
        padding=(1, 4),
    )


def daily_panel(data):
    d = data["daily"]

    today = today_key(data)
    i = find_index(d["time"], today)
    if i is None:
        return None

    sunrise = d["sunrise"][i].split("T")[1]
    sunset = d["sunset"][i].split("T")[1]
    uv = d["uv_index_max"][i]

    spark = sparkline(get_today_temps(data))
    uv_bar = bar(uv, 12)
    day_bar = day_position_bar(data, i)
    uv_level = (
        "[green bold]󰄬 Safe[/]"
        if uv <= 5
        else "[yellow bold]󰀪 High[/]"
        if uv <= 10
        else "[red bold]󰚌 Extreme[/]"
    )

    body = (
        f"Max: [bold red]{d['temperature_2m_max'][i]}°C[/bold red]   "
        f"Min: [bold cyan]{d['temperature_2m_min'][i]}°C[/bold cyan]\n\n"
        f"Trend:  {spark}\n\n"
        f"{day_bar}\n"
        f"↑ {sunrise:<45}{sunset} ↓\n\n"
        f"[yellow bold]󱣖[/]  UV Index  {uv_bar}  {uv} {uv_level}"
    )
    return Panel(
        body,
        title="[bold magenta][/] Today",
        border_style="magenta",
        box=box.ROUNDED,
        padding=(1, 4),
    )


def hourly_table(data, hours_ahead=6):
    h = data["hourly"]
    start = find_current_index(h, location_now(data))
    if start is None:
        return None

    end = min(start + hours_ahead, len(h["time"]))

    table = Table(
        title="[white]󱑆[/]  Next Hours",
        box=box.SIMPLE_HEAVY,
        highlight=True,
        expand=True,
    )
    table.add_column("Time", style="bold")
    table.add_column("Temp", justify="center")
    table.add_column("Sky", justify="center")
    table.add_column("Rain %", justify="center")

    for i in range(start, end):
        time_label = h["time"][i].split("T")[1]
        temp = h["temperature_2m"][i]
        icon, _ = get_icon(h["weather_code"][i], h["is_day"][i])
        rain = h["precipitation_probability"][i]
        color = temp_color(temp)
        table.add_row(time_label, f"[{color}]{temp}°C[/{color}]", icon, f"{rain}%")

    return table


def forecast_table(data):
    """A row per forecast day: weekday, sky, min/max temps, rain chance, UV."""
    d = data["daily"]
    days = d.get("time") or []
    codes = d.get("weather_code") or []
    rain = d.get("precipitation_probability_max") or []
    uv = d.get("uv_index_max") or []

    table = Table(
        title="[white][/]  Next Days",
        box=box.SIMPLE_HEAVY,
        highlight=True,
        expand=True,
    )
    table.add_column("Day", style="bold")
    table.add_column("Sky", justify="center")
    table.add_column("Min", justify="center")
    table.add_column("Max", justify="center")
    table.add_column("Rain %", justify="center")
    table.add_column("UV", justify="center")

    today = today_key(data)
    for i, day in enumerate(days):
        date = date_time(day)
        label = "Today" if day == today else date.strftime("%a %d %b")

        icon = "❓"
        if i < len(codes):
            icon, _ = get_icon(codes[i], is_day=1)

        t_min = d["temperature_2m_min"][i]
        t_max = d["temperature_2m_max"][i]
        rain_pct = f"{rain[i]}%" if i < len(rain) and rain[i] is not None else "-"
        uv_val = f"{uv[i]}" if i < len(uv) and uv[i] is not None else "-"

        table.add_row(
            label,
            icon,
            f"[{temp_color(t_min)}]{t_min}°C[/{temp_color(t_min)}]",
            f"[{temp_color(t_max)}]{t_max}°C[/{temp_color(t_max)}]",
            rain_pct,
            uv_val,
        )

    return table


def main():
    data = load_data()
    if not data:
        console.print("[red]⚠️ No weather data available[/]")
        return
    current = current_panel(data)

    if current is None:
        console.print("[yellow]⚠️ No current data is available.[/]")
    else:
        console.print(current)

    daily = daily_panel(data)

    if daily is None:
        console.print("[yellow]⚠️ No daily data is available.[/]")
    else:
        console.print(daily)

    hourly = hourly_table(data)
    if hourly is None:
        console.print("[yellow]⚠️ No hourly data is available.[/]")
    else:
        console.print(hourly)

    console.print(forecast_table(data))
