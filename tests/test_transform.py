import pandas as pd

from energy_pipeline.transform import build_hourly_table, clean_consumption, clean_weather


def raw_consumption(rows):
    """rows: list of (date_heure, nature, consommation)."""
    df = pd.DataFrame(rows, columns=["date_heure", "nature", "consommation"])
    for column in ["thermique", "eolien", "solaire", "hydraulique"]:
        df[column] = 10
    return df


def test_clean_consumption_converts_text_numbers():
    raw = raw_consumption([("2025-01-01T00:00:00+00:00", "Données définitives", "3000")])
    raw["eolien"] = "28"
    cleaned = clean_consumption(raw)
    assert cleaned.loc[0, "consumption_mw"] == 3000.0
    assert cleaned.loc[0, "wind_mw"] == 28.0


def test_clean_consumption_prefers_consolidated():
    raw = raw_consumption(
        [
            ("2025-01-01T00:00:00+00:00", "Données temps réel", 9999),
            ("2025-01-01T00:00:00+00:00", "Données consolidées", 3000),
        ]
    )
    cleaned = clean_consumption(raw)
    assert len(cleaned) == 1
    assert cleaned.loc[0, "consumption_mw"] == 3000.0


def test_clean_consumption_averages_within_the_hour():
    raw = raw_consumption(
        [
            ("2025-01-01T00:00:00+00:00", "Données définitives", 3000),
            ("2025-01-01T00:30:00+00:00", "Données définitives", 4000),
        ]
    )
    assert clean_consumption(raw).loc[0, "consumption_mw"] == 3500.0


def test_clean_consumption_hourly_in_utc_across_clock_change():
    # 30 March 2025: clocks go forward in France. In UTC the day still has 24 hours.
    times = pd.date_range("2025-03-30T00:00", "2025-03-30T23:30", freq="30min", tz="UTC")
    raw = raw_consumption([(t.isoformat(), "Données définitives", 3000) for t in times])
    cleaned = clean_consumption(raw)
    assert len(cleaned) == 24
    assert cleaned["timestamp"].is_unique
    assert str(cleaned["timestamp"].dt.tz) == "UTC"


def test_build_hourly_table_keeps_only_hours_present_in_both():
    consumption = clean_consumption(
        raw_consumption(
            [
                ("2025-01-01T00:00:00+00:00", "Données définitives", 3000),
                ("2025-01-01T01:00:00+00:00", "Données définitives", 3100),
            ]
        )
    )
    weather = clean_weather(
        pd.DataFrame(
            {
                "time": ["2025-01-01T01:00", "2025-01-01T02:00"],
                "temperature_2m": [8.0, 7.5],
                "wind_speed_10m": [12.0, 10.0],
                "relative_humidity_2m": [70, 72],
            }
        )
    )
    table = build_hourly_table(consumption, weather)
    assert len(table) == 1
    assert table.loc[0, "consumption_mw"] == 3100.0
    assert table.loc[0, "temperature_c"] == 8.0
