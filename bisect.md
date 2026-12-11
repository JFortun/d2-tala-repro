# Parent and merge commits on synthetic input

Six merges from the v0.10.1 to v0.11.0 range are each timed against their first parent. The inputs are `cases/small.d2`
(16 nodes, 40 edges) and `cases/medium.d2` (60 nodes, 110 edges), both from `gen.py` with seed 1. The machine is an
Apple M1 Pro on macOS 26.7.3.

## Range and status

The v0.10.1 to v0.11.0 range has 98 first-parent commits, out of 330 commits in total. Of the first-parent commits, 68
touch TALA paths. The range starts with #3182, the merge that brings the v0.10.1 release branch into master.

All six PRs below are in the range. GitHub's compare API reports each one as ahead of v0.10.1 with 0 commits behind
(`gh api repos/d2lang/d2/compare/v0.10.1...<sha>`):

| PR | Merge | Commits ahead of v0.10.1 |
|---|---|---:|
| [#3202](https://github.com/d2lang/d2/pull/3202) | `99648e8f9` | 86 |
| [#3208](https://github.com/d2lang/d2/pull/3208) | `255429049` | 97 |
| [#3250](https://github.com/d2lang/d2/pull/3250) | `bbe4f4804` | 236 |
| [#3270](https://github.com/d2lang/d2/pull/3270) | `224625db1` | 283 |
| [#3229](https://github.com/d2lang/d2/pull/3229) | `666e89dd6` | 298 |
| [#3275](https://github.com/d2lang/d2/pull/3275) | `e88dc829e` | 319 |

None was dropped, and none is already contained in v0.10.1.

The other merges in the range were not timed one by one. An earlier sampled run measured CPU at intervals of 1 to 21
commits, from 14 commits into the range to its tip, and refined each jump of 1.5x or more. Outside the six PRs, CPU
moved by at most about 13% between samples. The largest of those moves fell back by about 5% at the next sample. The
binaries from that run are no longer kept locally, so this is not re-measured here.

## CPU time

Each value is the minimum CPU time (user plus system) of 3 runs of the d2 binary built from that commit. The ratio
is merge over parent. Because each ratio compares a merge with its own first parent, the ratios do not depend on the
release binaries. The PR set did not change, so the table was not re-measured.

| PR | Title | small parent s | small merge s | small ratio | medium parent s | medium merge s | medium ratio |
|---|---|---:|---:|---:|---:|---:|---:|
| [#3202](https://github.com/d2lang/d2/pull/3202) | tala: trim unloaded prescaled node axes using routed face ports | 0.55 | 0.70 | 1.27 | 6.63 | 7.18 | 1.08 |
| [#3208](https://github.com/d2lang/d2/pull/3208) | tala: fix default-mode loop, hub and container drawings and try tighter gaps | 0.69 | 0.86 | 1.25 | 7.16 | 8.90 | 1.24 |
| [#3250](https://github.com/d2lang/d2/pull/3250) | tala: add quality-gated elastic node stretching and multi-port routing | 1.02 | 1.45 | 1.42 | 9.53 | 11.22 | 1.18 |
| [#3270](https://github.com/d2lang/d2/pull/3270) | tala: preserve nested diagram child anchors across LayoutNested | 1.46 | 2.31 | 1.59 | 11.51 | 15.86 | 1.38 |
| [#3229](https://github.com/d2lang/d2/pull/3229) | feat(shape): tailor per-shape default node padding | 2.30 | 2.42 | 1.05 | 16.02 | 15.37 | 0.96 |
| [#3275](https://github.com/d2lang/d2/pull/3275) | tala: compare local layouts, frame order and inventory packing | 2.42 | 2.45 | 1.01 | 15.26 | 17.39 | 1.14 |

Three rows were repeated with 5 runs on medium, because the single-run gaps were small. #3229 gave 15.92 s before and
15.31 s after (0.96x). #3250 gave 9.39 s and 11.08 s (1.18x). #3202 gave 6.58 s and 7.19 s (1.09x). Repeated runs of
the same merge spread by up to about 10% on this machine.

## Output

| PR | output identical, small | output identical, medium | changed lines, small | changed lines, medium | L and S commands, small | L and S commands, medium |
|---|---|---|---:|---:|---|---|
| #3202 | yes | yes | 0 | 0 | 70/30 to 70/30 | 256/146 to 256/146 |
| #3208 | yes | no | 0 | 794 | 70/30 to 70/30 | 256/146 to 241/131 |
| #3250 | no | yes | 255 | 0 | 86/46 to 72/32 | 338/224 to 338/224 |
| #3270 | yes | yes | 0 | 0 | 72/32 to 72/32 | 335/220 to 335/220 |
| #3229 | no | no | 263 | 828 | 72/32 to 71/31 | 335/220 to 288/177 |
| #3275 | yes | yes | 0 | 0 | 71/31 to 71/31 | 288/177 to 288/177 |

"Output identical" means the two SVG files match after the normalisation described below. "Changed lines" counts
differing lines after each file is split after every `>`. L and S are the line and smooth-curve path commands.

## Notes

- #3270 and #3202 add CPU without changing the output. #3270 costs 1.59x on small and 1.38x on medium.
- #3202 is less certain. The table has 1.27x on small and 1.08x on medium. A later rebuild of both commits, run on a
  machine under heavy load (1-minute load average 14 to 27), gave 1.46x on small (1.55x in a second run) and 1.10x
  on medium. Its small case renders in about 0.5 s of CPU, so a few percent of noise moves the ratio a lot. Read
  it as about 1.1x to 1.5x. The same rebuild gave #3270 1.58x on small and 1.38x on medium, and the SVGs of all four
  pairs were identical after the normalisation below.
- #3275 also leaves the output unchanged, and costs 1.01x on small and 1.14x on medium.
- #3229 changes the output but adds no CPU on these inputs. On medium, the L and S path commands fall from 335 and
  220 to 288 and 177.

## How the outputs were compared

1. Replace the value of `data-d2-version` with `V`.
2. Replace every `d2-` followed by digits with `d2-N`. These are class ids that depend on the build label.
3. Compare the two strings.

No other text changes. Content-derived ids stay as they are, so real output changes still show up.

## How the binaries were built

Each commit was built from a `git archive` of its tree with `go build` and
`-ldflags -X github.com/d2lang/d2/lib/version.Version=<label>`. The label is the short SHA, which is why
`data-d2-version` differs between rows. The release binaries were not used for this table.

## Rebuild a row

```
git clone https://github.com/d2lang/d2 d2-src
cd d2-src
git checkout 224625db1
go build -o d2 .
./d2 --version
```

The example uses the merge commit for #3270. Use any SHA from the Commits table, including the first parent.

Every commit in the table declares `go 1.27.4` in `go.mod`, so use Go 1.27.4 or newer. With the default
`GOTOOLCHAIN=auto`, the `go` command fetches that toolchain itself. A source build prints a Go pseudo-version from
`--version`, not a release tag. The clone is about 0.9 GB, and it took 6.5 minutes on our connection.

To list the merges in the range, run `git log --first-parent --oneline v0.10.1..v0.11.0`.

Then time a parent and its merge with the same code path as `bench.py`:

```
python3 bench.py --versions --bin parent=/path/to/parent/d2 --bin merge=/path/to/merge/d2 --cases small medium
```

The first `--bin` is the baseline, so the ratio column reads merge over parent.

## Commits

| PR | merge | first parent |
|---|---|---|
| [#3202](https://github.com/d2lang/d2/pull/3202) | `99648e8f9` | `a038045d6` |
| [#3208](https://github.com/d2lang/d2/pull/3208) | `255429049` | `466ec668e` |
| [#3250](https://github.com/d2lang/d2/pull/3250) | `bbe4f4804` | `6e3539414` |
| [#3270](https://github.com/d2lang/d2/pull/3270) | `224625db1` | `c65eb6799` |
| [#3229](https://github.com/d2lang/d2/pull/3229) | `666e89dd6` | `0ce9660b9` |
| [#3275](https://github.com/d2lang/d2/pull/3275) | `e88dc829e` | `f18335686` |
