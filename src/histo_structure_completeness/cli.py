"""Click CLI for histo-structure-completeness."""

from __future__ import annotations

import json
from pathlib import Path

import click
from rich.console import Console
from rich.table import Table

from histo_structure_completeness.core import CompletenessFetcher
from histo_structure_completeness.http import DEFAULT_CACHE_DIR

console = Console()


@click.command()
@click.argument("pdb_ids", nargs=-1, required=True)
@click.option("--output", "-o", type=click.Path(file_okay=False, dir_okay=True), default=None,
              help="Optional output dir; writes {pdb_id}.json per entry.")
@click.option("--cache-dir", type=click.Path(file_okay=False, dir_okay=True, path_type=Path),
              default=None, help="HTTP cache dir (default: ~/.cache/histo_structure_completeness).")
@click.option("--refresh", is_flag=True, help="Bypass cache and re-fetch.")
@click.option("--molecule-types", is_flag=True, help="Attach molecule type/name per chain (extra API call).")
@click.option("--json", "as_json", is_flag=True, help="Print the raw result JSON instead of a table.")
def main(pdb_ids: tuple[str, ...], output: str | None, cache_dir: Path | None,
         refresh: bool, molecule_types: bool, as_json: bool) -> None:
    """Compute observed-residue completeness for PDB entries from PDBe.

    For each PDB_ID, reports the residue-weighted fraction of modelled residues
    actually observed in the experimental density (0-1).

    Example:
        histo-structure-completeness 1ao7 3x14
    """
    fetcher = CompletenessFetcher(cache_dir=cache_dir, refresh=refresh,
                                  include_molecule_types=molecule_types)
    result = fetcher.run(list(pdb_ids), output)

    if as_json:
        console.print_json(json.dumps(result))
        return

    table = Table(title="PDBe observed-residue completeness")
    table.add_column("PDB ID", style="cyan")
    table.add_column("Completeness", style="green")
    table.add_column("Observed / total", style="magenta")
    table.add_column("Chains", style="yellow")
    for res in result["results"]:
        if res["found"]:
            c = res["completeness"]
            table.add_row(res["pdb_id"], f"{c['completeness']:.4f}",
                          f"{c['observed_residues']}/{c['total_residues']}", str(c["n_chains"]))
        else:
            table.add_row(res["pdb_id"], "[red]no data[/red]", "—", "—")
    console.print(table)
    console.print(f"[bold]Total:[/bold] {result['total_found']}/{result['total_pdbs']} found"
                  + (f", written to [cyan]{output}[/cyan]" if output else ""))
    console.print(f"[dim]Cache:[/dim] {cache_dir or DEFAULT_CACHE_DIR}")


if __name__ == "__main__":
    main()
