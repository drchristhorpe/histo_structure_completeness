"""PDBe observed-residues access + completeness computation.

Wraps the PDBe REST ``observed_residues_ratio`` endpoint:
  https://www.ebi.ac.uk/pdbe/api/pdb/entry/observed_residues_ratio/{pdb_id}

which reports, per entity/chain, the number of modelled residues and the ratio
that were actually observed in the density. Completeness = observed / total,
residue-weighted across chains. Optionally uses the ``molecules`` endpoint to
attach a molecule type/name to each chain.

Self-contained: no dependency on the histofyi ``providers`` library.
"""

from __future__ import annotations

import json
from pathlib import Path

from histo_structure_completeness.http import DEFAULT_CACHE_DIR, cached_get

PDBE_OBSERVED_API = "https://www.ebi.ac.uk/pdbe/api/pdb/entry/observed_residues_ratio"
PDBE_MOLECULES_API = "https://www.ebi.ac.uk/pdbe/api/pdb/entry/molecules"


def _get_json(url: str, pid: str, cache_dir: Path, refresh: bool):
    text = cached_get(url, cache_dir, refresh)
    if not text:
        return None
    try:
        return json.loads(text).get(pid)
    except ValueError:
        return None


def fetch_observed_residues(pdb_id: str, cache_dir: Path | None = None,
                            refresh: bool = False) -> dict | None:
    """Return the raw observed_residues_ratio payload for ``pdb_id``, or None."""
    cache_dir = cache_dir if cache_dir is not None else DEFAULT_CACHE_DIR
    pid = pdb_id.lower()
    return _get_json(f"{PDBE_OBSERVED_API}/{pid}", pid, cache_dir, refresh)


def fetch_molecule_types(pdb_id: str, cache_dir: Path | None = None,
                         refresh: bool = False) -> dict[str, dict]:
    """Map chain_id -> {molecule_type, molecule_name} from the molecules endpoint.

    Returns {} if unavailable (the completeness metric does not require it)."""
    cache_dir = cache_dir if cache_dir is not None else DEFAULT_CACHE_DIR
    pid = pdb_id.lower()
    rows = _get_json(f"{PDBE_MOLECULES_API}/{pid}", pid, cache_dir, refresh)
    out: dict[str, dict] = {}
    if not rows:
        return out
    # A chain can be listed by several molecule entries (polymer + bound waters /
    # ligands). Prefer the polymer: don't let a non-polymer entry overwrite one.
    for mol in rows:
        mtype = mol.get("molecule_type") or ""
        is_polymer = "polypeptide" in mtype or "polynucleotide" in mtype or "polymer" in mtype
        names = mol.get("molecule_name") or []
        name = names[0] if isinstance(names, list) and names else (names or None)
        for ch in mol.get("in_chains", []):
            prev = out.get(ch)
            if prev is not None and prev.get("_polymer") and not is_polymer:
                continue  # keep the polymer mapping
            out[ch] = {"molecule_type": mol.get("molecule_type"), "molecule_name": name,
                       "_polymer": is_polymer}
    # drop the internal marker
    for v in out.values():
        v.pop("_polymer", None)
    return out


def compute_completeness(pdb_id: str, cache_dir: Path | None = None,
                         refresh: bool = False, include_molecule_types: bool = False) -> dict | None:
    """Compute observed-residue completeness for one PDB id.

    Returns a dict:
      {pdb_id, completeness (float 0-1, residue-weighted), total_residues,
       observed_residues, n_chains,
       chains: [{entity_id, chain_id, number_residues, observed_ratio,
                 observed_residues, [molecule_type, molecule_name]}]}
    or None if the entry has no observed-residues data.

    Completeness is Σ(number_residues·observed_ratio) / Σ(number_residues) over
    all chains — the fraction of modelled residues actually resolved in density.
    """
    payload = fetch_observed_residues(pdb_id, cache_dir, refresh)
    if not payload:
        return None
    mol_types = fetch_molecule_types(pdb_id, cache_dir, refresh) if include_molecule_types else {}

    chains = []
    total = 0.0
    observed = 0.0
    for entity_id, entity_chains in payload.items():
        for c in entity_chains:
            nres = c.get("number_residues", 0) or 0
            ratio = c.get("observed_ratio", 0.0) or 0.0
            obs = nres * ratio
            total += nres
            observed += obs
            row = {"entity_id": entity_id, "chain_id": c.get("chain_id"),
                   "number_residues": nres, "observed_ratio": round(ratio, 4),
                   "observed_residues": round(obs, 1)}
            if include_molecule_types and c.get("chain_id") in mol_types:
                row.update(mol_types[c["chain_id"]])
            chains.append(row)

    if total == 0:
        return None
    return {
        "pdb_id": pdb_id.lower(),
        "completeness": round(observed / total, 4),
        "total_residues": int(round(total)),
        "observed_residues": int(round(observed)),
        "n_chains": len(chains),
        "chains": chains,
    }
