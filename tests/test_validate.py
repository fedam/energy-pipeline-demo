import pandas as pd
import pandera.errors
import pytest

from energy_pipeline.validate import validate_consumption, validate_hourly


def hourly(**overrides):
    df = pd.DataFrame(
        {
            "timestamp": pd.date_range("2025-01-01", periods=3, freq="1h", tz="UTC"),
            "consumption_mw": [3000.0, 3100.0, 3200.0],
            "solar_mw": [0.0, 0.0, 5.0],
            "wind_mw": [10.0, 12.0, 9.0],
            "hydro_mw": [500.0, 510.0, 520.0],
            "thermal_mw": [100.0, 100.0, 100.0],
            "temperature_c": [8.0, 7.5, 7.0],
            "wind_kmh": [12.0, 10.0, 9.0],
            "humidity_pct": [70.0, 72.0, 75.0],
        }
    )
    for column, values in overrides.items():
        df[column] = values
    return df


def test_validate_hourly_accepts_good_data():
    validate_hourly(hourly())


def test_validate_hourly_rejects_negative_consumption():
    with pytest.raises(pandera.errors.SchemaErrors):
        validate_hourly(hourly(consumption_mw=[3000.0, -50.0, 3200.0]))


def test_validate_hourly_rejects_duplicate_timestamps():
    same_hour = pd.to_datetime(["2025-01-01T00:00"] * 2 + ["2025-01-01T01:00"], utc=True)
    with pytest.raises(pandera.errors.SchemaErrors):
        validate_hourly(hourly(timestamp=same_hour))


def test_validate_consumption_reports_every_problem_at_once():
    raw = pd.DataFrame(
        {
            "date_heure": ["2025-01-01T00:00:00+00:00", "2025-01-01T00:30:00+00:00"],
            "nature": ["Données définitives", "Something new"],
            "consommation": ["3000", "-1"],
            "solaire": [0, 0],
            "eolien": ["28", "30"],
            "hydraulique": [500, 500],
            "thermique": [100, 100],
        }
    )
    with pytest.raises(pandera.errors.SchemaErrors) as error:
        validate_consumption(raw)
    failing_columns = set(error.value.failure_cases["column"])
    assert {"nature", "consommation"} <= failing_columns
