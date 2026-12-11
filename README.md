# d2 TALA slowdown in v0.11.0: synthetic repro

This project times `d2 --layout tala` with the official d2 v0.10.1 and v0.11.0 release binaries. On the synthetic
graphs here, v0.11.0 uses 2.35 to 4.91 times the CPU time of v0.10.1 in the default configuration.

## Requirements

- macOS or Linux, on arm64 or amd64. We ran it on macOS arm64 only. The Linux archives exist under the same naming
  pattern for both versions (checked with HEAD requests), but we did not download or run them.
- Python 3.10 or newer, because the scripts use `int | None`. We used Python 3.15.
- Network for the first run. The two release archives are 17 to 18 MB each. Downloads and extracted binaries go to
  `bin/`, about 115 MB in total.

## Run it

```
python3 bench.py --seeds 1
python3 bench.py --cases reject --seeds 1
```

The first command took 3 minutes 11 seconds on the machine below. The second took 4 minutes 42 seconds. Plain
`python3 bench.py` runs the same cases without the `--tala-seeds=1` rows, and it skips `reject`, which is slow.

`bench.py` downloads each release archive and its `SHA256SUMS`, checks the SHA-256, and extracts only `bin/d2`. It
renders each case with `d2 --layout tala cases/<name>.d2 out/<name>.<binary>.svg`. Each row reports the minimum wall
time and the minimum CPU time over `--runs` runs (default 3). CPU time is the user plus system time of the d2
process, taken from `getrusage` deltas. The `x CPU` column divides by the first binary in the run order. By default
that is v0.10.1, so each v0.11.0 row shows v0.11.0 over v0.10.1. The outcome is `ok`, `rejected` (stderr contains
`work exceeds limit`), or `error`.

## Cases

| Case | Nodes | Edges | Notes |
|---|---:|---:|---|
| `small` | 16 | 40 | Chosen for at least 3x CPU and 1 s wall time on v0.11.0. A 14-node graph reached 3x but ran at about 1 s wall time, so it had no margin. |
| `medium` | 60 | 110 | |
| `large` | 120 | 220 | |
| `small-no-icons` | 16 | 40 | The `small` graph without the icon lines. |
| `small-direction-right` | 16 | 40 | The `small` graph with `direction: right`. |
| `reject` | 150 | 500 | TALA rejects it with `work exceeds limit` on both versions, in under 35 s wall time. |

`gen.py` writes these files. Each node is a card with an icon, a label and explicit style keys. Most edges are plain,
and a few are bidirectional, labelled or dashed. Edge endpoints come from preferential attachment, so a few nodes
become hubs. The icons are five small SVG shapes written next to each `.d2` file, because d2 resolves icon paths
relative to the `.d2` file when it reads a file. To regenerate `small`:

```
python3 gen.py --nodes 16 --edges 40 --seed 1 -o cases/small.d2
```

## Results

Machine: Apple M1 Pro, macOS 26.7.3, arm64, Python 3.15.3. These are the outputs of the two commands above, run in
a fresh copy of this project with no `bin/` or `out/`. The absolute times will differ on your machine. The ratios
should not change much.

| case | binary | seeds | min wall s | min CPU s | x CPU vs first binary | SVG bytes | outcome |
|---|---|---:|---:|---:|---:|---:|---|
| large | v0.10.1 | default | 4.10 | 17.83 | 1.00 | 228110 | ok |
| large | v0.11.0 | default | 13.33 | 41.85 | 2.35 | 225494 | ok |
| large | v0.10.1 | 1 | 3.05 | 4.81 | 1.00 | 258329 | ok |
| large | v0.11.0 | 1 | 12.08 | 21.41 | 4.45 | 225494 | ok |
| medium | v0.10.1 | default | 1.99 | 6.41 | 1.00 | 89210 | ok |
| medium | v0.11.0 | default | 7.61 | 17.37 | 2.71 | 86848 | ok |
| medium | v0.10.1 | 1 | 1.87 | 2.27 | 1.00 | 99143 | ok |
| medium | v0.11.0 | 1 | 6.23 | 10.22 | 4.51 | 87693 | ok |
| small-direction-right | v0.10.1 | default | 0.19 | 0.49 | 1.00 | 29332 | ok |
| small-direction-right | v0.11.0 | default | 1.05 | 2.42 | 4.90 | 31028 | ok |
| small-direction-right | v0.10.1 | 1 | 0.15 | 0.17 | 1.00 | 30939 | ok |
| small-direction-right | v0.11.0 | 1 | 1.67 | 2.82 | 16.98 | 27900 | ok |
| small-no-icons | v0.10.1 | default | 0.18 | 0.50 | 1.00 | 25269 | ok |
| small-no-icons | v0.11.0 | default | 0.96 | 1.94 | 3.85 | 24649 | ok |
| small-no-icons | v0.10.1 | 1 | 0.17 | 0.19 | 1.00 | 25269 | ok |
| small-no-icons | v0.11.0 | 1 | 0.95 | 1.45 | 7.72 | 23935 | ok |
| small | v0.10.1 | default | 0.17 | 0.48 | 1.00 | 29199 | ok |
| small | v0.11.0 | default | 1.14 | 2.37 | 4.91 | 27979 | ok |
| small | v0.10.1 | 1 | 0.16 | 0.18 | 1.00 | 29199 | ok |
| small | v0.11.0 | 1 | 1.03 | 1.54 | 8.48 | 28407 | ok |

| case | binary | seeds | min wall s | min CPU s | x CPU vs first binary | SVG bytes | outcome |
|---|---|---:|---:|---:|---:|---:|---|
| reject | v0.10.1 | default | 17.17 | 65.80 | 1.00 | 0 | rejected |
| reject | v0.11.0 | default | 32.46 | 112.34 | 1.71 | 0 | rejected |
| reject | v0.10.1 | 1 | 13.37 | 18.62 | 1.00 | 0 | rejected |
| reject | v0.11.0 | 1 | 29.77 | 44.19 | 2.37 | 0 | rejected |

First stderr line of each run that did not return ok:

- reject, v0.10.1, seeds default: err: failed to compile cases/reject.d2: all TALA seed attempts failed: seed 1: TALA route-search work limit exceeded: TALA EdgeRouting flavor ShortestToLongest work exceeds limit 120000000
- reject, v0.11.0, seeds default: err: failed to compile cases/reject.d2: all TALA seed attempts failed: seed 1: TALA route-search work limit exceeded: TALA EdgeRouting flavor ShortestToLongest work exceeds limit 120000000
- reject, v0.10.1, seeds 1: err: failed to compile cases/reject.d2: all TALA seed attempts failed: seed 1: TALA route-search work limit exceeded: TALA EdgeRouting flavor ShortestToLongest work exceeds limit 120000000
- reject, v0.11.0, seeds 1: err: failed to compile cases/reject.d2: all TALA seed attempts failed: seed 1: TALA route-search work limit exceeded: TALA EdgeRouting flavor ShortestToLongest work exceeds limit 120000000

## What to look at

Compare each `v0.11.0` row with the `v0.10.1` row for the same case and configuration. In the default configuration,
v0.11.0 uses 4.91x the CPU on `small`, 2.71x on `medium` and 2.35x on
`large`. Wall time grows more, because d2 uses several cores: 6.7x on `small` (0.17 s to 1.14 s), 3.8x on `medium`
(1.99 s to 7.61 s) and 3.3x on `large` (4.10 s to 13.33 s).

## What we tried

- `--tala-seeds=1`: v0.11.0 uses 8.48x the CPU of v0.10.1 on `small`, 4.51x on
  `medium` and 4.45x on `large`. The seed count does not explain the gap.
- Without the icon lines (`small-no-icons`): 3.85x with default seeds, against 4.91x
  for `small` with icons.
- `direction: right` (`small-direction-right`): 4.90x with default seeds.
- `reject`: v0.11.0 takes 1.89x the wall time of v0.10.1 before it fails (32.5 s against
  17.2 s). With one seed the ratio is 2.23x (29.8 s against
  13.4 s).

## Bisect

[bisect.md](bisect.md) times six merges from the v0.10.1 to v0.11.0 range against their first parents. All six are
after v0.10.1. #3270 adds 1.4x to 1.6x CPU and #3202 about 1.1x to 1.5x, both with identical output. #3208, #3250 and
#3275 add 1.0x to 1.4x each. #3229 adds none on these inputs.

## Limits

- The inputs are synthetic, so ratios on real graphs can differ. #3229 is the merge where these inputs show no CPU
  cost (see bisect.md).
- One machine, and repeated runs moved by a few percent to about 10%. Compare the ratios, not single numbers.
- The bisect numbers come from source builds that are no longer kept locally, so they have not been re-measured against
  the release binaries. They compare each merge with its own first parent, so they do not depend on the release
  binaries.

## Files

- `gen.py`: deterministic generator for the cases.
- `bench.py`: downloads the release binaries, checks them, and times the cases.
- `cases/`: generated inputs, with `cases/icons/` beside them.
- `bisect.md`: parent and merge results, the range status, and the rebuild steps.
- `.gitignore`: ignores `bin/`, `out/` and `__pycache__/`.
