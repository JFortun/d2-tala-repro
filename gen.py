#!/usr/bin/env python3
"""Generates a synthetic flat D2 diagram of icon cards for the TALA timing repro.

Usage: python3 gen.py --nodes 24 --edges 50 --seed 1 -o cases/small.d2 [--no-icons] [--direction right]

The graph depends only on --nodes, --edges and --seed. Flags that change the rendering keep the same random
draws, so the --no-icons and --direction variants describe the same graph. Icons are written to icons/ next to
the output file, because d2 resolves relative icon paths against the .d2 file when it reads a file.
"""

import argparse
import random
from pathlib import Path

SHAPES = {
    "circle": '<circle cx="12" cy="12" r="9" fill="#4f6d7a"/>',
    "square": '<rect x="4" y="4" width="16" height="16" fill="#4f6d7a"/>',
    "triangle": '<polygon points="12,3 21,20 3,20" fill="#4f6d7a"/>',
    "diamond": '<polygon points="12,2 22,12 12,22 2,12" fill="#4f6d7a"/>',
    "hexagon": '<polygon points="12,2 21,7 21,17 12,22 3,17 3,7" fill="#4f6d7a"/>',
}
EDGE_COLOURS = ["#D7DFDD", "#7A8A99", "#3B6E8F"]
EDGE_LABELS = ["reads", "writes", "publishes", "calls"]
ISOLATED_SHARE = 0.1
BIDIRECTIONAL_SHARE = 0.04
LABELLED_SHARE = 0.06
DASHED_SHARE = 0.15
EMPHASIS_SHARE = 0.37


def build_edges(
    rng: random.Random, node_ids: list[str], edges: int
) -> list[tuple[str, str, bool]]:
    degree = {node: 0 for node in node_ids}
    seen: set[frozenset[str]] = set()
    result: list[tuple[str, str, bool]] = []
    attempts = 0
    while len(result) < edges:
        attempts += 1
        if attempts > edges * 200:
            raise SystemExit(
                f"cannot place {edges} distinct edges on {len(node_ids)} nodes"
            )
        weights = [degree[node] + 1 for node in node_ids]
        a, b = rng.choices(node_ids, weights=weights, k=2)
        if a == b or frozenset((a, b)) in seen:
            continue
        seen.add(frozenset((a, b)))
        degree[a] += 1
        degree[b] += 1
        result.append((a, b, rng.random() < BIDIRECTIONAL_SHARE))
    return result


def render(
    nodes: int, edges: int, seed: int, no_icons: bool, direction: str | None
) -> str:
    rng = random.Random(seed)
    width = len(str(nodes))
    node_ids = [f"n{i:0{width}d}" for i in range(1, nodes + 1)]
    isolated = int(nodes * ISOLATED_SHARE)
    connected = node_ids[: nodes - isolated]
    edge_rows = build_edges(rng, connected, edges)

    lines = [f"# Synthetic flat diagram: {nodes} nodes, {edges} edges, seed {seed}"]
    if direction:
        lines.append(f"direction: {direction}")
    lines.append("")
    for index, node in enumerate(node_ids, start=1):
        shape = rng.choice(sorted(SHAPES))
        emphasised = rng.random() < EMPHASIS_SHARE
        lines.append(f"{node}: {{")
        lines.append(f'  label: "component-{index:0{width}d}"')
        if not no_icons:
            lines.append(f"  icon: icons/{shape}.svg")
            lines.append("  icon.near: top-center")
            lines.append("  label.near: bottom-center")
        lines.append("  style.border-radius: 6")
        lines.append('  style.fill: "#ffffff"')
        lines.append('  style.stroke: "#D7DFDD"')
        lines.append("  style.stroke-width: 1")
        if emphasised:
            lines.append("  style.bold: true")
            lines.append("  style.font-size: 16")
        lines.append("}")
    lines.append("")
    for source, target, bidirectional in edge_rows:
        arrow = "<->" if bidirectional else "->"
        label_draw = rng.random()
        label = f': "{rng.choice(EDGE_LABELS)}"' if label_draw < LABELLED_SHARE else ""
        colour = rng.choice(EDGE_COLOURS)
        dashed = rng.random() < DASHED_SHARE
        lines.append(f"{source} {arrow} {target}{label} {{")
        lines.append(f'  style.stroke: "{colour}"')
        if dashed:
            lines.append("  style.stroke-dash: 4")
        lines.append("}")
    return "\n".join(lines) + "\n"


def write_icons(directory: Path) -> None:
    icons = directory / "icons"
    icons.mkdir(parents=True, exist_ok=True)
    for name, shape in SHAPES.items():
        (icons / f"{name}.svg").write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">{shape}</svg>\n',
            encoding="utf-8",
        )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--nodes", type=int, required=True)
    parser.add_argument("--edges", type=int, required=True)
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("-o", "--output", type=Path, required=True)
    parser.add_argument("--no-icons", action="store_true")
    parser.add_argument("--direction", choices=["right", "down", "left", "up"])
    args = parser.parse_args()
    if args.nodes < 2 or args.edges < 1:
        raise SystemExit("need at least 2 nodes and 1 edge")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        render(args.nodes, args.edges, args.seed, args.no_icons, args.direction),
        encoding="utf-8",
    )
    if not args.no_icons:
        write_icons(args.output.parent)
    print(
        f"wrote {args.output} ({args.nodes} nodes, {args.edges} edges, seed {args.seed})"
    )


if __name__ == "__main__":
    main()
