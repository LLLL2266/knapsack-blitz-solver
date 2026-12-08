#!/usr/bin/env python3
"""Exact 0/1 knapsack solver (Python 3.13, stdlib only).

Reads a batch of cases from /input/<id>.in (or MAKEFUN_INPUT_DIR / argv[1] /
stdin as fallback) and writes one optimal total value per case to
/output/<id>.out (or MAKEFUN_OUTPUT_DIR / argv[2]).

Per case the cheapest exact method is chosen from the four bounds the
statement guarantees: capacity DP, value DP, meet-in-the-middle, or the
all-items-fit sum.
"""

import os
import sys
from bisect import bisect_right

FRONTIER_ABORT = 768
VALUE_DC_THRESHOLD = 100000


def frontier_scan(items, w_cap):
    """Pareto-frontier scan; returns None once the frontier gets too big."""
    frontier = [(0, 0)]
    for wt, val in items:
        merged = frontier + [(w + wt, v + val) for w, v in frontier
                             if w + wt <= w_cap]
        merged.sort()
        pruned = []
        best_v = -1
        i = 0
        m = len(merged)
        while i < m:
            w = merged[i][0]
            v = merged[i][1]
            j = i + 1
            while j < m and merged[j][0] == w:
                if merged[j][1] > v:
                    v = merged[j][1]
                j += 1
            if v > best_v:
                pruned.append((w, v))
                best_v = v
            i = j
        frontier = pruned
        if len(frontier) > FRONTIER_ABORT:
            return None
    return frontier[-1][1]


def capacity_dp(items, w_cap):
    """DP over capacities: dp[w] = best value with total weight exactly <= w."""
    dp = [0] * (w_cap + 1)
    for wt, val in items:
        dp[wt:] = [x if x >= y + val else y + val
                   for x, y in zip(dp[wt:], dp)]
    return dp[w_cap]


def solve_case(items, w_cap, total_value):
    """Pick the cheapest exact method for this case and return the optimum."""
    n = len(items)
    cap = n * w_cap
    val = n * total_value
    if n <= 30:
        half_cost = (1 << (n // 2)) * 8
        if half_cost < cap and half_cost < val:
            return meet_in_the_middle(items, w_cap)
    if cap <= val:
        if n > 500:
            items = reduce_by_weight(items, w_cap)
            if len(items) != n:
                n = len(items)
                cap = n * w_cap
        if cap > 20000:
            got = frontier_scan(items, w_cap)
            if got is not None:
                return got
        return capacity_dp(items, w_cap)
    if val > VALUE_DC_THRESHOLD:
        return value_dp_dc(items, w_cap, total_value)
    return value_dp(items, w_cap, total_value)


def resolve_paths():
    """Return (input_path, output_path) following the kit contract."""
    in_path = None
    out_path = None
    if len(sys.argv) > 1:
        in_path = sys.argv[1]
    if len(sys.argv) > 2:
        out_path = sys.argv[2]
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if in_path is None and in_dir:
        try:
            names = sorted(os.listdir(in_dir))
        except OSError:
            names = []
        for name in names:
            if name.endswith(".in"):
                in_path = os.path.join(in_dir, name)
                break
    if out_path is None and out_dir and in_path:
        stem = os.path.basename(in_path)
        if stem.endswith(".in"):
            stem = stem[:-3]
        out_path = os.path.join(out_dir, stem + ".out")
    return in_path, out_path


def read_numbers(in_path):
    if in_path is not None:
        with open(in_path, "rb") as fh:
            data = fh.read()
    else:
        data = sys.stdin.buffer.read()
    return list(map(int, data.split()))


def main():
    in_path, out_path = resolve_paths()
    nums = read_numbers(in_path)
    if not nums:
        if out_path is not None:
            with open(out_path, "w") as fh:
                fh.write("")
        return
    pos = 0
    t = nums[pos]
    pos += 1
    answers = []
    for _ in range(t):
        n = nums[pos]
        w_cap = nums[pos + 1]
        pos += 2
        if n == 0 or w_cap == 0:
            # No usable items (or no room): skip this case's 2n numbers.
            pos += 2 * n
            answers.append("0")
            continue
        weights = nums[pos:pos + 2 * n:2]
        values = nums[pos + 1:pos + 2 * n:2]
        pos += 2 * n
        if sum(weights) <= w_cap:
            # Bound (4), fast path: every item fits, the answer is the
            # total value.
            answers.append(str(sum(values)))
            continue
        items = [(wt, val) for wt, val in zip(weights, values)
                 if wt <= w_cap and val > 0]
        if not items:
            answers.append("0")
            continue
        if sum(wt for wt, _ in items) <= w_cap:
            # Bound (4) for the usable items: some items are heavier than
            # W, but every usable one fits (value-0 items add nothing).
            answers.append(str(sum(val for _, val in items)))
            continue
        total_value = sum(val for _, val in items)
        answers.append(str(solve_case(items, w_cap, total_value)))
    text = "\n".join(answers)
    if answers:
        text += "\n"
    if out_path is not None:
        with open(out_path, "w") as fh:
            fh.write(text)
    else:
        sys.stdout.write(text)


def meet_in_the_middle(items, w_cap):
    """Enumerate both halves, prune dominated pairs, binary-search matches."""
    half = len(items) // 2
    left = items[:half]
    right = items[half:]

    def enum_part(part):
        pts = [(0, 0)]
        for wt, val in part:
            # Merge the new points in, then prune dominated ones right
            # away: keeping the frontier small keeps every later sort and
            # the final binary search cheap.
            merged = pts + [(w + wt, v + val) for w, v in pts
                            if w + wt <= w_cap]
            merged.sort()
            pruned = []
            best_v = -1
            i = 0
            m = len(merged)
            while i < m:
                w = merged[i][0]
                v = merged[i][1]
                j = i + 1
                while j < m and merged[j][0] == w:
                    if merged[j][1] > v:
                        v = merged[j][1]
                    j += 1
                if v > best_v:
                    pruned.append((w, v))
                    best_v = v
                i = j
            pts = pruned
        return pts

    a = enum_part(left)
    b = enum_part(right)
    b_w = [w for w, _ in b]
    b_v = [v for _, v in b]
    best = 0
    for w, v in a:
        room = w_cap - w
        k = bisect_right(b_w, room) - 1
        if k >= 0 and v + b_v[k] > best:
            best = v + b_v[k]
    return best


def reduce_by_weight(items, w_cap):
    """Exact reduction: for one weight w keep only floor(W/w) best items.

    An optimum uses at most floor(W/w) copies of weight w, so dropping the
    rest cannot change the answer.
    """
    by_w = {}
    for wt, val in items:
        by_w.setdefault(wt, []).append(val)
    kept = []
    for wt, vals in by_w.items():
        limit = w_cap // wt
        if len(vals) > limit:
            vals.sort(reverse=True)
            vals = vals[:limit]
        kept.extend((wt, v) for v in vals)
    return kept


def value_dp(items, w_cap, total_value):
    """DP over values: dp[v] = least weight achieving total value v."""
    inf = 10 ** 30
    dp = [inf] * (total_value + 1)
    dp[0] = 0
    for wt, val in items:
        dp[val:] = [x if x <= y + wt else y + wt
                    for x, y in zip(dp[val:], dp)]
    for v in range(total_value, -1, -1):
        if dp[v] <= w_cap:
            return v
    return 0


def value_dp_dc(items, w_cap, total_value):
    """Value DP with divide-and-conquer min-plus convolution per value group.

    Items sharing one value v0 are taken in ascending-weight order, so their
    prefix sums are convex; the argmin of the min-plus convolution is then
    monotone in m and a D&C pass computes each remainder class in
    O(M log M) instead of O(M * k).
    """
    inf = 10 ** 30
    dp = [inf] * (total_value + 1)
    dp[0] = 0
    groups = {}
    for wt, val in items:
        groups.setdefault(val, []).append(wt)
    for v0, wts in groups.items():
        wts.sort()
        k = len(wts)
        pref = [0]
        for w in wts:
            pref.append(pref[-1] + w)
        ndp = [inf] * (total_value + 1)
        for r in range(min(v0, total_value + 1)):
            # Remainder class as a plain list: g[j] = dp[r + j*v0].
            g = dp[r::v0]
            m_max = len(g) - 1
            h = [inf] * (m_max + 1)
            # h[m] = min_j g[j] + pref[m - j], j in [max(0, m-k), m].
            # pref is convex, so the argmin j* is nondecreasing in m:
            # D&C over m with an opt range over j.
            # (Only narrow the range once a finite best is found: when
            # every candidate at mid is inf, best_j is meaningless.)
            stack = [(0, m_max, 0, m_max)]
            while stack:
                lo, hi, olo, ohi = stack.pop()
                if lo > hi:
                    continue
                mid = (lo + hi) // 2
                best = inf
                best_j = -1
                jlo = mid - k if mid - k > olo else olo
                jhi = mid if mid < ohi else ohi
                for j in range(jlo, jhi + 1):
                    cand = g[j] + pref[mid - j]
                    if cand < best:
                        best = cand
                        best_j = j
                h[mid] = best
                if best_j < 0:
                    stack.append((mid + 1, hi, olo, ohi))
                    stack.append((lo, mid - 1, olo, ohi))
                else:
                    stack.append((mid + 1, hi, best_j, ohi))
                    stack.append((lo, mid - 1, olo, best_j))
            ndp[r::v0] = h
        dp = ndp
    for v in range(total_value, -1, -1):
        if dp[v] <= w_cap:
            return v
    return 0


if __name__ == "__main__":
    main()
