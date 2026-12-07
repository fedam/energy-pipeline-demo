import shutil
from pathlib import Path

import pandas as pd
import pytest
import requests

from energy_pipeline import pipeline

FROZEN = Path(__file__).resolve().parents[1] / "data" / "frozen"


@pytest.fixture
def no_internet(monkeypatch):
    def refuse(*args, **kwargs):
        raise requests.ConnectionError("no internet in this test")

    monkeypatch.setattr(requests, "get", refuse)


def data_dir_with_frozen_copy(folder: Path) -> Path:
    shutil.copytree(FROZEN, folder / "frozen")
    return folder


def test_pipeline_frozen_runs_offline(tmp_path, no_internet):
    output = pipeline.run("frozen", data_dir_with_frozen_copy(tmp_path))
    table = pd.read_parquet(output)
    assert len(table) > 10_000
    assert table["consumption_mw"].notna().all()


def test_pipeline_is_idempotent(tmp_path, no_internet):
    data_dir = data_dir_with_frozen_copy(tmp_path)
    first = pd.read_parquet(pipeline.run("frozen", data_dir))
    second = pd.read_parquet(pipeline.run("frozen", data_dir))
    assert len(second) == len(first)
    assert second["timestamp"].is_unique


def test_pipeline_works_in_path_with_spaces_and_accents(tmp_path, no_internet):
    data_dir = tmp_path / "Mes données 2026"
    data_dir.mkdir()
    output = pipeline.run("frozen", data_dir_with_frozen_copy(data_dir))
    assert output.exists()


def test_pipeline_rejects_unknown_source(tmp_path):
    with pytest.raises(ValueError, match="frozen"):
        pipeline.run("excel", tmp_path)


def test_main_reports_bad_data_without_saving(tmp_path, monkeypatch, caplog):
    data_dir = data_dir_with_frozen_copy(tmp_path)
    bad_file = data_dir / "frozen" / "consumption_paca.csv"
    raw = pd.read_csv(bad_file, sep=";")
    raw.loc[5, "consommation"] = -40
    raw.to_csv(bad_file, sep=";", index=False)
    monkeypatch.setenv("DATA_DIR", str(data_dir))
    monkeypatch.setattr("sys.argv", ["pipeline", "--source", "frozen"])

    with pytest.raises(SystemExit) as exit_info:
        pipeline.main()

    assert exit_info.value.code == 1
    assert "validation failed" in caplog.text
    assert not (data_dir / "processed" / pipeline.OUTPUT_NAME).exists()
