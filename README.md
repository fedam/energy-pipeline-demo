# energy-pipeline

Hourly electricity consumption in Provence-Alpes-Côte d'Azur, joined with Marseille weather.
Built step by step in the TPs of the M2 SID course "Processus Data" (Aix-Marseille University, 2026-2027).

## What it does

```
ingest  ->  validate  ->  transform  ->  validate  ->  save
(APIs or frozen copy)     (clean, hourly, join)        data/processed/energy_hourly.parquet
```

Sources (open data, no API key):

- Consumption: ODRÉ éCO2mix regional data, region 93.
- Weather: Open-Meteo archive, Marseille.

## Install

With `uv` (recommended):

```
uv sync
```

With conda:

```
conda create -n mlops python=3.12
conda activate mlops
pip install -e . --group dev
```

## Run

```
uv run python -m energy_pipeline.pipeline --source frozen     # offline, uses data/frozen/
uv run python -m energy_pipeline.pipeline --source api        # last 10 days from the APIs
```

Conda users: activate the environment and drop `uv run`.

Running it twice is safe: the output never contains the same hour twice.

## Test

```
uv run pytest
uv run ruff check
```

## Settings

`config.toml` holds the settings. Set the `DATA_DIR` environment variable to store data elsewhere.

## Output columns

| Column | Meaning |
|---|---|
| `timestamp` | Start of the hour, UTC |
| `consumption_mw` | Mean regional consumption over the hour (MW) |
| `solar_mw`, `wind_mw`, `hydro_mw`, `thermal_mw` | Mean regional production by source (MW) |
| `temperature_c`, `wind_kmh`, `humidity_pct` | Weather in Marseille |
