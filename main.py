"""0/1 Knapsack Blitz -- exact solver, Python 3.13 standard library only.

Reads one batch of knapsack instances from /input/<id>.in and writes one
answer line per case to /output/<id>.out.

Input format: first line T (number of cases); each case starts with a line
"N W" (item count, capacity), followed by N lines "weight value".
Output: T lines, each the maximum total value fitting in capacity W.

Every case meets at least one of four bounds, so an exact method is always
fast: (1) n*W <= 2,000,000, (2) n*total-value <= 2,000,000, (3) n <= 30,
(4) every usable item fits.  The solver picks the cheapest exact method
per case: sum when everything fits, meet-in-the-middle for n <= 30, a
dynamic program over capacities or over values otherwise, and a Pareto
frontier as a general fallback.  Per case the solver tries the frontier
first (usually the fastest) and falls back to the cheaper DP when the
frontier grows large.  No heuristics, no approximations: every
answer is the exact optimum.
"""

import os
from bisect import bisect_right

INPUT_DIR = os.environ.get("KNAPSACK_INPUT_DIR", "/input")
OUTPUT_DIR = os.environ.get("KNAPSACK_OUTPUT_DIR", "/output")


def dp_capacity(items, cap):
    """Exact 0/1 knapsack by DP over capacities.

    dp[w] = best value with total weight exactly at most w.  The slice on
    the right-hand side is a copy of the previous item's state, so each
    item is used at most once.  List comprehensions plus map(max, ...) keep
    the inner work at C speed.
    """
    dp = [0] * (cap + 1)
    for wt, val in items:
        cand = [x + val for x in dp[: cap + 1 - wt]]
        dp[wt:] = list(map(max, dp[wt:], cand))
    return dp[cap]


def dp_value(items, cap, total_value):
    """Exact 0/1 knapsack by DP over values.

    dp[v] = least weight achieving total value v (INF when unreachable).
    The answer is the largest v with dp[v] <= cap.
    """
    inf = 1 << 62
    dp = [inf] * (total_value + 1)
    dp[0] = 0
    cur_max = 0
    for wt, val in items:
        cand = [x + wt for x in dp[: total_value + 1 - val]]
        dp[val:] = list(map(min, dp[val:], cand))
        cur_max += val
    for v in range(cur_max, -1, -1):
        if dp[v] <= cap:
            return v
    return 0


def _pareto_subsets(part, cap):
    """All subset (weight, value) pairs of part, pruned to Pareto-optimal.

    Kept sorted by weight with strictly increasing values, so for any
    weight limit the best partner is found by binary search.
    """
    sums = [(0, 0)]
    for wt, val in part:
        sums += [(w + wt, v + val) for w, v in sums if w + wt <= cap]
    sums.sort()
    pruned = []
    best = -1
    for w, v in sums:
        if v > best:
            if pruned and pruned[-1][0] == w:
                pruned[-1] = (w, v)
            else:
                pruned.append((w, v))
            best = v
    return pruned


def meet_in_middle(items, cap):
    """Exact 0/1 knapsack by meet in the middle (n <= 30)."""
    half = len(items) // 2
    left = _pareto_subsets(items[:half], cap)
    right = _pareto_subsets(items[half:], cap)
    r_weights = [w for w, _ in right]
    r_values = [v for _, v in right]
    best = 0
    for w, v in left:
        i = bisect_right(r_weights, cap - w) - 1
        if i >= 0 and v + r_values[i] > best:
            best = v + r_values[i]
    return best


class _FrontierTooBig(Exception):
    """The Pareto frontier grew past the abort limit: a DP is cheaper."""


def frontier(items, cap, limit=None):
    """Exact 0/1 knapsack by Pareto frontier (general fallback).

    Keeps, after each item, the list of (weight, value) pairs no other
    pair beats, sorted by weight with strictly increasing values.  When
    limit is set and the frontier grows past it, raises _FrontierTooBig
    so the caller can fall back to a dynamic program instead: the
    frontier only wins while it stays small next to the capacity or the
    total value, and a large frontier means the DP is cheaper.
    """
    front = [(0, 0)]
    for wt, val in items:
        new = [(w + wt, v + val) for w, v in front if w + wt <= cap]
        merged = sorted(front + new)
        pruned = []
        best = -1
        for w, v in merged:
            if v > best:
                if pruned and pruned[-1][0] == w:
                    pruned[-1] = (w, v)
                else:
                    pruned.append((w, v))
                best = v
        front = pruned
        if limit is not None and len(front) > limit:
            raise _FrontierTooBig
    return front[-1][1]


def solve_case(items, cap):
    """Maximum total value of a subset of items with total weight <= cap."""
    base = 0
    usable = []
    for wt, val in items:
        if wt > cap or val == 0:
            continue
        if wt == 0:
            base += val
        else:
            usable.append((wt, val))
    if not usable:
        return base
    n = len(usable)
    total_weight = sum(w for w, _ in usable)
    if total_weight <= cap:
        return base + sum(v for _, v in usable)
    total_value = sum(v for _, v in usable)
    cells_cap = n * cap
    cells_val = n * total_value
    if n <= 30:
        # Meet in the middle costs about 2**(n/2) subset steps; a DP
        # with far fewer cells than that is cheaper, so take it instead.
        cheapest = cells_cap if cells_cap <= cells_val else cells_val
        if cheapest <= 2_000_000 and cheapest < 3 * (1 << (n // 2 + 1)):
            if cells_cap <= cells_val:
                return base + dp_capacity(usable, cap)
            return base + dp_value(usable, cap, total_value)
        return base + meet_in_middle(usable, cap)
    if cells_cap <= 2_000_000 or cells_val <= 2_000_000:
        # The Pareto frontier is usually much faster than either DP,
        # but only while it stays small; abort to the cheaper DP when
        # it grows past a quarter of the smaller bound.
        limit = min(cap, total_value) // 4
        try:
            return base + frontier(usable, cap, limit)
        except _FrontierTooBig:
            if cells_cap <= cells_val:
                return base + dp_capacity(usable, cap)
            return base + dp_value(usable, cap, total_value)
    # No bound met (outside the stated contract): still try the
    # frontier first with an abort limit, then the cheaper DP.
    limit = min(cap, total_value) // 4
    try:
        return base + frontier(usable, cap, limit)
    except _FrontierTooBig:
        if cells_cap <= cells_val:
            return base + dp_capacity(usable, cap)
        return base + dp_value(usable, cap, total_value)


def main():
    names = [f for f in os.listdir(INPUT_DIR) if f.endswith(".in")]
    names.sort()
    in_path = os.path.join(INPUT_DIR, names[0])
    with open(in_path, "rb") as fh:
        nums = list(map(int, fh.read().split()))
    pos = 0
    t = nums[pos] if nums else 0
    pos += 1
    answers = []
    for _ in range(t):
        n = nums[pos]
        cap = nums[pos + 1]
        pos += 2
        items = [(nums[pos + 2 * i], nums[pos + 2 * i + 1]) for i in range(n)]
        pos += 2 * n
        answers.append(str(solve_case(items, cap)))
    out_name = names[0][:-3] + ".out"
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    with open(os.path.join(OUTPUT_DIR, out_name), "w") as fh:
        fh.write("\n".join(answers))
        if answers:
            fh.write("\n")


if __name__ == "__main__":
    main()
