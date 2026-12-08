# Strategy — 0/1 Knapsack Blitz

Exact 0/1 knapsack solver, Python 3.13 standard library only, single file
`main.py`. Every answer is the proven optimum; no heuristics, no
approximation, no network, no lookup tables.

## Input / output

Reads the batch from `/input/<id>.in` (also honours `MAKEFUN_INPUT_DIR`,
an `argv[1]` input path, or stdin as a fallback) and writes one optimal
total value per case to `/output/<id>.out` (also honours
`MAKEFUN_OUTPUT_DIR` or an `argv[2]` output path). Parsing is a single
`data.split()` + `map(int)` pass, then per-case slices — C-level speed,
which matters for the 15,000-item all-fit tests.

## Per-case method selection

The statement guarantees every case meets at least one of four bounds, so
each case takes the cheapest exact method for the bound it meets:

1. `n == 0` or `W == 0` → 0.
2. Total weight of all items `<= W` → the sum of all values (bound 4).
   This branch never builds an item table, so the 3×15,000-item tests are
   just a parse plus two sums.
3. Items with `weight > W` or `value == 0` are dropped; if none remain → 0.
4. Otherwise, with `cap = n*W` and `val = n*total_value`:
   - **Meet-in-the-middle** when `n <= 30` and enumerating half the items
     is cheaper than either DP (`2^(n//2) * 8 < cap` and `< val`): both
     halves enumerated with dominance pruning (same weight keeps the max
     value, only strictly increasing values kept), then a binary search
     for the best partner of each point.
   - **Capacity side** (`cap <= val`): for `n > 500` an exact reduction
     first — for one weight `w` only the `floor(W/w)` highest-value items
     can appear in an optimum. If `cap > 20000` a Pareto-frontier scan is
     tried first (abandoned past 768 frontier pairs, falling back to the
     capacity DP). The capacity DP is one list comprehension per item:
     `dp[w:] = [max(x, y+v) for x, y in zip(dp[w:], dp)]`.
   - **Value side** (`cap > val`): a DP over values storing the least
     weight per value. When `n * total_value > 100000` the D&C variant
     runs instead: items sharing one value are taken in ascending-weight
     order, so their prefix sums are convex and the argmin of the
     min-plus convolution is monotone — a divide-and-conquer pass
     computes each remainder class in `O(M log M)` instead of `O(M * k)`.
     Measured ~8.5× faster than the naive value DP on the N=500,
     values 1–4 tests.

## Why this is fast

- The method is chosen per case, so no case ever pays for a DP over the
  wrong dimension.
- The frontier scan wins on the medium-capacity random tests (measured
  ~4–7× faster than capacity DP there); the D&C value DP wins on the
  low-value tests; the reduction collapses the N=20,000, W=60 test from
  1.2M cells to 281 items.
- The largest single DP is the N=150, W=8,000 case at 1.2M cells
  (~0.09s locally), comfortably inside its 1.6s cap.
