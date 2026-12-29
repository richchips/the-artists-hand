"""Offline checks for public snapshots. HTTP responses below are synthetic."""

import csv
import io
import json

import pytest
from conftest import CHALLENGE_FILE, REPO_ROOT

from artist_hand.datasets.lock import ChallengeRegistry
from artist_hand.datasets.manifest import DatasetManifest
from artist_hand.ingestion import pilot
from artist_hand.ingestion.http import Fetcher
from scripts import museum_tracker, vermeer_rights_census


def test_tracker_and_survey_cli_agree(monkeypatch, capsys):
    data = museum_tracker.load("datasets/fresh-v1/survey.json")
    monkeypatch.setattr(pilot, "survey", lambda *args: data)
    pilot.main(["survey", "--config", str(REPO_ROOT / "configs/fresh_corpus.json")])
    assert "16 eligible before delivery" in capsys.readouterr().out
    assert museum_tracker.render() == (REPO_ROOT / "docs/museums.md").read_text(encoding="utf-8")


def test_census_integrity():
    with (vermeer_rights_census.CASE / "rights_census.csv").open(encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    registry = ChallengeRegistry.from_json(CHALLENGE_FILE)
    vermeer_rights_census.validate_rows(rows, registry)
    assert all(row["object_url"].startswith("https://") and row["retrieved_on"] for row in rows)
    with pytest.raises(ValueError, match="duplicate"):
        vermeer_rights_census.validate_rows(rows + rows[:1], registry)
    with pytest.raises(ValueError, match="challenge"):
        vermeer_rights_census.validate_rows([r for r in rows if r["role"] != "challenge"], registry)


def test_berlin_does_not_assume_rights(monkeypatch):
    record = {
        "object_inventory_number": "X",
        "object_dimensions": "",
        "object_name": "Synthetic",
        "object_institution": {"institution_name": "Synthetic"},
    }
    monkeypatch.setattr(Fetcher, "get_json", lambda self, url: record)
    row = vermeer_rights_census.smb_row("X", "https://example.org", "2026-11-29")
    assert not row["licence"] and "non-commercial" not in row["notes"]
    assert row["iiif_available"] == "unknown"
    with pytest.raises(RuntimeError, match="inventory"):
        vermeer_rights_census.smb_row("Y", "https://example.org", "2026-11-29")


def test_metadata_read_bounded_when_server_ignores_range(monkeypatch):
    url = "https://example.org/image"
    response = io.BytesIO(b"123456789")
    response.geturl = lambda: url
    monkeypatch.setattr("urllib.request.urlopen", lambda *args, **kwargs: response)
    assert Fetcher(frozenset({"example.org"})).get(url, {"Range": "bytes=0-3"}) == b"1234"


@pytest.mark.parametrize(
    "path",
    sorted((REPO_ROOT / "experiments").glob("*/report.json")),
    ids=lambda path: path.parent.name,
)
def test_report_manifest_hash(path):
    source = json.loads(path.read_text(encoding="utf-8"))["provenance"]
    manifest = REPO_ROOT / "datasets" / source["dataset_version"] / "manifest.json"
    assert (
        DatasetManifest.model_validate_json(manifest.read_bytes()).content_hash()
        == source["manifest_hash"]
    )
