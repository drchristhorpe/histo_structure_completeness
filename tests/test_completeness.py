"""Completeness tests over real committed PDBe fixtures, HTTP stubbed."""

import json
from pathlib import Path

import pytest
from click.testing import CliRunner

from histo_structure_completeness import CompletenessFetcher, compute_completeness
from histo_structure_completeness.cli import main
import histo_structure_completeness.sources.pdbe as pdbe

FIX = Path(__file__).parent / "fixtures" / "pdbe"


@pytest.fixture(autouse=True)
def stub_http(monkeypatch):
    def fake_get(url, cache_dir, refresh=False, **kw):
        # url ends with /{endpoint}/{pid}
        parts = url.rstrip("/").split("/")
        pid, endpoint = parts[-1].lower(), parts[-2]
        f = FIX / f"{pid}-{endpoint}.json"
        return f.read_text() if f.exists() else None
    monkeypatch.setattr(pdbe, "cached_get", fake_get)


def test_partial_completeness_1ao7():
    # chains D (0.563) and E (0.853) are partially observed; A/B/C complete
    c = compute_completeness("1ao7")
    assert c["n_chains"] == 5
    assert c["total_residues"] == 275 + 100 + 9 + 204 + 245
    # residue-weighted: (275*.996+100+9+204*.563+245*.853)/833 ≈ 0.848
    assert c["completeness"] == 0.8484
    assert c["completeness"] < 1.0


def test_full_completeness_3x14():
    c = compute_completeness("3x14")
    assert c["completeness"] == 1.0
    assert c["observed_residues"] == c["total_residues"] == 384


def test_ranking_by_completeness():
    # 3x14 (1.0) must rank above 1ao7 (<1.0)
    a = compute_completeness("1ao7")["completeness"]
    b = compute_completeness("3x14")["completeness"]
    assert b > a


def test_molecule_types_attach():
    c = compute_completeness("1ao7", include_molecule_types=True)
    chain_a = next(ch for ch in c["chains"] if ch["chain_id"] == "A")
    assert chain_a["molecule_type"] == "polypeptide(L)"
    assert "HLA class I" in chain_a["molecule_name"]


def test_missing_returns_not_found():
    res = CompletenessFetcher().fetch_one("9zzz")
    assert not res["found"] and res["completeness"] is None


def test_run_writes_json(tmp_path):
    out = tmp_path / "comp"
    r = CompletenessFetcher().run(["1ao7", "3x14"], out)
    assert r["total_found"] == 2
    written = json.loads((out / "3x14.json").read_text())
    assert written["completeness"] == 1.0


def test_cli_table():
    res = CliRunner().invoke(main, ["1ao7", "3x14"])
    assert res.exit_code == 0
    assert "1.0000" in res.output and "completeness" in res.output.lower()
