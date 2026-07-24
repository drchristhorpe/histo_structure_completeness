# histo_structure_completeness

Compute **observed-residue completeness** for PDB entries — the residue-weighted
fraction of modelled residues that were actually resolved in the experimental
density — from the PDBe REST API.

Part of the [histo_tools](https://github.com/drchristhorpe/histo_tools) family.
Self-contained: embeds its own PDBe HTTP client, **no dependency on the histofyi
`providers` library**.

Ships as a Python library, a `histo-structure-completeness` CLI, and a Claude skill.
Requires Python 3.11+.

## What it computes

For each PDB id, from the PDBe `observed_residues_ratio` endpoint (per entity/chain
`number_residues` and `observed_ratio`):

```
completeness = Σ (number_residues × observed_ratio)  /  Σ number_residues
```

i.e. the fraction of modelled residues actually observed, residue-weighted across
chains (0–1). A structure with disordered/unmodelled loops scores below 1.0.

Combined with resolution (see `histo_experimental_info_fetch`), this is the basis
for choosing the best deposited structure of a given complex.

## Install

```bash
uv sync
uv tool install .
```

## CLI

```bash
histo-structure-completeness PDB_ID [PDB_ID ...] [--output DIR] [--molecule-types] [--cache-dir DIR] [--refresh] [--json]
```

```bash
histo-structure-completeness 1ao7 3x14
# PDB ID | Completeness | Observed / total | Chains
# 1ao7   | 0.8484       | 707/833          | 5
# 3x14   | 1.0000       | 384/384          | 3
```

- `--molecule-types` attaches a molecule type/name to each chain (one extra API call).
- `--output DIR` writes `{pdb_id}.json` per entry; `--json` prints the full structure.

## Library

```python
from histo_structure_completeness import compute_completeness, CompletenessFetcher

compute_completeness("1ao7")
# {"pdb_id": "1ao7", "completeness": 0.8484, "total_residues": 833,
#  "observed_residues": 707, "n_chains": 5, "chains": [...]}

CompletenessFetcher().run(["1ao7", "3x14"], output_dir="./completeness/")
```

## Data source

PDBe REST API `observed_residues_ratio` endpoint (and, with `--molecule-types`,
the `molecules` endpoint), PDB ids lowercased:
`https://www.ebi.ac.uk/pdbe/api/pdb/entry/observed_residues_ratio/{pdb_id}`.

## Development

```bash
uv sync && uv run pytest
```

Tests run against real committed PDBe fixtures (`1ao7` partially observed, `3x14`
fully observed) with the HTTP layer stubbed — no network. See `docs/PLAN.md` for
design rationale and `CHANGELOG.md` for release history.
