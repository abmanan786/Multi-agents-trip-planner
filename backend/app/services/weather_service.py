"""Weather for the trip dates: local sample data, or optionally Open-Meteo."""

import logging
from datetime import date, timedelta

import httpx

from app.schemas import DailyWeather, Destination, WeatherData
from app.utils.data_loader import TravelData
from app.utils.validators import today

logger = logging.getLogger(__name__)
OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"
FORECAST_DAYS = 16  # Open-Meteo has no forecast beyond this


class WeatherService:
    def __init__(self, data: TravelData, provider: str = "local", client: httpx.Client | None = None):
        self._data = data
        self._provider = provider
        self._client = client

    def get_weather(self, destination: Destination, start: date, days: int) -> WeatherData:
        """Open-Meteo is tried only if enabled; any problem falls back to local data."""
        if self._provider == "open_meteo":
            if start + timedelta(days=days - 1) < today() + timedelta(days=FORECAST_DAYS):
                try:
                    return self._from_open_meteo(destination, start, days)
                except (httpx.HTTPError, KeyError, TypeError, ValueError) as exc:
                    logger.warning("Open-Meteo unavailable (%s); using local data", type(exc).__name__)
        return self._from_local(destination, start, days)

    def _season_note(self, destination: Destination, month: int) -> str:
        seasons = self._data.weather[destination.id].seasons
        return next((s.note for s in seasons if month in s.months), destination.weather_info)

    def _from_local(self, destination: Destination, start: date, days: int) -> WeatherData:
        months = self._data.weather[destination.id].months
        daily = []
        for offset in range(days):
            day = start + timedelta(days=offset)
            temperature = destination.monthly_temperatures[day.month]
            info = months[day.month]
            daily.append(DailyWeather(
                date=day, min_temp_c=temperature.min_c, max_temp_c=temperature.max_c,
                rain_chance_percent=round(info.rainy_days / 30 * 100),
                # monthly average spread evenly over 30 days
                rainfall_mm=round(destination.monthly_rainfall_mm[day.month] / 30, 1),
                condition=info.condition))
        return WeatherData(
            source="local_monthly_estimate", daily=daily,
            note="Estimated from sample monthly averages. This is not a real-time forecast.",
            season_note=self._season_note(destination, start.month))

    def _from_open_meteo(self, destination: Destination, start: date, days: int) -> WeatherData:
        params = {
            "latitude": destination.latitude, "longitude": destination.longitude,
            "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum,precipitation_probability_max",
            "timezone": "Asia/Karachi", "start_date": start.isoformat(),
            "end_date": (start + timedelta(days=days - 1)).isoformat(),
        }
        client = self._client or httpx.Client(timeout=8)
        try:
            response = client.get(OPEN_METEO_URL, params=params)
            response.raise_for_status()
            rows = response.json()["daily"]
        finally:
            if self._client is None:
                client.close()
        if len(rows["time"]) != days:
            raise ValueError("incomplete forecast")
        daily = []
        for i in range(days):
            chance = round(rows["precipitation_probability_max"][i] or 0)
            daily.append(DailyWeather(
                date=rows["time"][i], min_temp_c=rows["temperature_2m_min"][i],
                max_temp_c=rows["temperature_2m_max"][i], rain_chance_percent=chance,
                rainfall_mm=rows["precipitation_sum"][i] or 0,
                condition="Rain or snow likely" if chance >= 50 else "Mostly dry"))
        return WeatherData(
            source="open_meteo_forecast", daily=daily,
            note="Forecast from Open-Meteo at planning time. Conditions can change.",
            season_note=self._season_note(destination, start.month))
