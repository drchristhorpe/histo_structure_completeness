# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

## [0.1.0]

### Added

- Initial release: `CompletenessFetcher` and `compute_completeness` for computing
  observed-residue completeness from the PDBe `observed_residues_ratio` endpoint.
- Completeness = Σ(number_residues × observed_ratio) / Σ number_residues — the
  residue-weighted fraction of modelled residues resolved in density (0–1), with
  per-chain breakdown.
- Optional `--molecule-types` attaches molecule type/name per chain from the
  `molecules` endpoint, preferring the polymer entry over co-listed waters/ligands.
- Self-contained embedded PDBe HTTP client with retry on 429/5xx and best-effort
  disk caching — **no dependency on the histofyi `providers` library**.
- CLI: `histo-structure-completeness PDB_ID ... [--output DIR] [--molecule-types] [--cache-dir DIR] [--refresh] [--json]`.
- Tests over real committed PDBe fixtures (1ao7 partial 0.8484, 3x14 full 1.0),
  network-free via a stubbed HTTP layer, including a polymer-vs-water regression test.
