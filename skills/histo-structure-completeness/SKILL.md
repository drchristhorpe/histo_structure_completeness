---
name: histo-structure-completeness
description: >
  Compute observed-residue completeness for PDB entries from the PDBe REST API —
  the residue-weighted fraction of modelled residues actually resolved in the
  experimental density (0-1), with a per-chain breakdown. Use when you need to
  know how complete/ordered a deposited structure is, e.g. to pick the best
  structure of a complex to benchmark against (a high-resolution structure with
  large unmodelled loops may be worse than a fully-ordered one). Ships a Python
  library, the histo-structure-completeness CLI, and this skill.
---

# histo-structure-completeness

Compute observed-residue completeness for PDB entries from PDBe. Part of the
histo_tools family; self-contained (embeds its own PDBe HTTP client, no
dependency on the histofyi `providers` library).

## When to use

You have one or more PDB codes and want the fraction of their modelled residues
that are actually resolved — typically to rank deposited structures of the same
complex by quality, alongside resolution.

## The metric

`completeness = Σ(number_residues × observed_ratio) / Σ number_residues`, the
residue-weighted mean of per-chain observed ratios (0–1). 1.0 = every modelled
residue resolved; lower = disordered/unmodelled regions.

## CLI

```bash
histo-structure-completeness 1ao7 3x14              # table
histo-structure-completeness 1ao7 --molecule-types  # attach chain molecule types
histo-structure-completeness 1ao7 -o ./completeness  # write {pdb_id}.json per entry
histo-structure-completeness 1ao7 --json            # full result JSON
```

## Library

```python
from histo_structure_completeness import compute_completeness, CompletenessFetcher

compute_completeness("1ao7")
# {"pdb_id": "1ao7", "completeness": 0.8484, "total_residues": 833,
#  "observed_residues": 707, "n_chains": 5, "chains": [...]}

CompletenessFetcher().run(["1ao7", "3x14"], output_dir="./completeness/")
```

## Notes

- Completeness is residue-weighted, so short disordered chains don't dominate and
  a fully-ordered structure scores 1.0.
- `--molecule-types` prefers the polymer over co-listed waters/ligands when a
  chain appears in several molecule entries.
- Data source: `https://www.ebi.ac.uk/pdbe/api/pdb/entry/observed_residues_ratio/{pdb_id}`.
- Complements `histo_experimental_info_fetch` (resolution/method) — the two
  together drive best-structure selection.
