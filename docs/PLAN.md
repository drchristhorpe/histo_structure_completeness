# histo_structure_completeness design plan

## 1. Purpose

Quantify how *complete* a deposited structure is — the fraction of its modelled
residues that were actually resolved in the experimental density. Together with
resolution and experimental method, completeness decides which deposited
structure of a given complex is the best benchmark reference (a high-resolution
structure with large unmodelled regions may be worse than a slightly
lower-resolution but fully-ordered one).

## 2. Data source: PDBe observed_residues_ratio

```
https://www.ebi.ac.uk/pdbe/api/pdb/entry/observed_residues_ratio/{pdb_id}
```

Returns, per entity, a list of chains each with `number_residues` (modelled
length) and `observed_ratio` (fraction observed in density, 0–1). The optional
`molecules` endpoint provides molecule type/name per chain.

## 3. The completeness metric

```
completeness = Σ (number_residues × observed_ratio)  /  Σ number_residues
```

**Residue-weighted mean of observed ratios**, over all chains. Rationale:

- Weighting by chain length means a short disordered peptide doesn't dominate a
  long well-ordered heavy chain, and vice versa — the metric reflects the
  fraction of the *whole* modelled structure that is resolved.
- It is bounded [0, 1], comparable across structures with different chain counts,
  and monotonic (more disorder → lower score).
- Simpler alternatives (unweighted mean of ratios; min ratio) either over-weight
  short chains or discard information; the residue-weighted mean is the natural
  "what fraction of atoms/residues did we actually see" quantity.

## 4. Chain molecule types (optional)

With `--molecule-types`, the `molecules` endpoint is queried and a
type/name attached per chain. A chain can appear under several molecule entries
(the polymer plus bound waters/ligands sharing the same `in_chains`); the mapping
**prefers the polymer entry** so a chain is not mislabelled "water". This is
opt-in because it costs an extra API call and isn't needed for the scalar metric.

## 5. Self-containment & caching

Embeds a minimal `http.py` (cached GET, retry on 429/5xx, graceful 404 → None,
best-effort disk cache that degrades to no-cache if the cache dir isn't writable).
No dependency on the histofyi `providers` library.

## 6. Scope

Completeness only. Resolution/method come from `histo_experimental_info_fetch`;
coordinates from `histo_pdbe_fetch`. Selecting the best structure per complex is
done downstream by combining these tools' outputs.

## 7. Testing

Tests run against real committed fixtures — `1ao7` (chains D/E partially observed,
overall 0.8484) and `3x14` (fully observed, 1.0) — with the HTTP layer
monkeypatched, so the suite needs no network. Includes a regression test that
chain A of 1ao7 resolves to its polypeptide, not a co-listed water entity.
