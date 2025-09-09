import typer
from pathlib import Path
from . import graph_build, simplify as simplify_mod, flow as flow_mod

app = typer.Typer(help="Traffic modelling CLI")


@app.command()
def build(place: str = typer.Option(..., help="Place name for OSMnx graph"),
          out: Path = typer.Option(..., help="Output path for graphml")):
    """Build a drivable street graph for a place and save to GraphML."""
    G = graph_build.build_graph(place)
    graph_build.save_graphml(G, out)
    typer.echo(f"Saved graph to {out}")


@app.command()
def simplify(_in: Path = typer.Option(..., help="Input GraphML path"),
             out: Path = typer.Option(..., help="Output simplified GraphML path")):
    """Simplify a graph by collapsing neighbourhoods into supernodes (placeholder)."""
    G = graph_build.load_graphml(_in)
    Gs = simplify_mod.simplify_graph(G)
    graph_build.save_graphml(Gs, out)
    typer.echo(f"Saved simplified graph to {out}")


@app.command("attach-flow")
def attach_flow(graph: Path = typer.Option(..., help="GraphML path"),
                flows: Path = typer.Option(..., help="CSV of node flows"),
                out: Path = typer.Option(..., help="Output GraphML with flows")):
    """Attach node flow time-series from CSV to the graph (placeholder)."""
    G = graph_build.load_graphml(graph)
    Gf = flow_mod.attach_flows(G, flows)
    graph_build.save_graphml(Gf, out)
    typer.echo(f"Saved graph with flows to {out}")


def main():
    app()


if __name__ == "__main__":
    main()


