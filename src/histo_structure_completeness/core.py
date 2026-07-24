"""Public library API: observed-residue completeness for PDB entries.

For each PDB id, compute the residue-weighted fraction of modelled residues that
were actually observed in the experimental density. Optionally write one JSON
file per entry to an output folder.
"""

from __future__ import annotations

import json
from pathlib import Path

from histo_structure_completeness.http import DEFAULT_CACHE_DIR
from histo_structure_completeness.sources.pdbe import compute_completeness


class CompletenessFetcher:
    """Compute PDBe observed-residue completeness for one or more PDB entries.

    ``cache_dir`` defaults to ``~/.cache/histo_structure_completeness``;
    ``refresh=True`` bypasses the on-disk cache. ``include_molecule_types``
    attaches a molecule type/name to each chain (one extra API call per entry).
    """

    def __init__(self, cache_dir: Path | None = None, refresh: bool = False,
                 include_molecule_types: bool = False) -> None:
        self.cache_dir = cache_dir if cache_dir is not None else DEFAULT_CACHE_DIR
        self.refresh = refresh
        self.include_molecule_types = include_molecule_types

    def fetch_one(self, pdb_id: str) -> dict:
        """Compute completeness for one PDB id.

        Returns {pdb_id, found, completeness (dict|None), errors}.
        """
        pid = pdb_id.lower()
        try:
            comp = compute_completeness(pid, self.cache_dir, self.refresh,
                                        self.include_molecule_types)
        except Exception as e:  # noqa: BLE001 - report, don't abort a batch
            return {"pdb_id": pid, "found": False, "completeness": None, "errors": [str(e)]}
        if comp is None:
            return {"pdb_id": pid, "found": False, "completeness": None,
                    "errors": ["no_observed_residues_data"]}
        return {"pdb_id": pid, "found": True, "completeness": comp, "errors": []}

    def run(self, pdb_ids: list[str], output_dir: str | Path | None = None) -> dict:
        """Compute completeness for each PDB id; optionally write per-entry JSON.

        Returns {results: [...], total_pdbs, total_found}.
        """
        out_path = Path(output_dir) if output_dir is not None else None
        if out_path is not None:
            out_path.mkdir(parents=True, exist_ok=True)

        results = []
        found = 0
        for pdb_id in pdb_ids:
            res = self.fetch_one(pdb_id)
            if res["found"]:
                found += 1
                if out_path is not None:
                    (out_path / f"{res['pdb_id']}.json").write_text(
                        json.dumps(res["completeness"], indent=2), encoding="utf-8")
            results.append(res)
        return {"results": results, "total_pdbs": len(pdb_ids), "total_found": found}
