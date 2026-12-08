# Knapsack Blitz Solver

[![make.fun](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313.svg)](https://make.fun/c/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![rank](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/mietrea519-cyber/knapsack-blitz-solver/rank.svg)](https://make.fun/c/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![reward](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/mietrea519-cyber/knapsack-blitz-solver/reward.svg)](https://make.fun/c/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)

An exact 0/1 knapsack solver in Python 3.13 (standard library only),
built for the [0/1 Knapsack Blitz: Fastest Solver Wins](https://make.fun/c/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
bounty on make.fun. Every answer is the exact optimum — no heuristics,
no approximations.

## How it runs

The grader runs `main.py` once per test case. It reads the batch of
instances from `/input/<id>.in` and writes one answer line per case to
`/output/<id>.out`.

Input format: the first line holds `T`, the number of cases. Each case
starts with a line `N W` (item count, capacity), followed by `N` lines
of `weight value`. The output is `T` lines, each the maximum total value
fitting in capacity `W`.

## How it stays fast

Every case meets at least one of four bounds, so an exact method is
always fast: `n*W <= 2,000,000`, `n*total-value <= 2,000,000`,
`n <= 30`, or every usable item fits. The solver picks the cheapest
exact method per case:

- everything fits: take all usable items;
- `n <= 30`: meet in the middle, with Pareto-pruned subset lists;
- otherwise: a Pareto-frontier pass first (usually the fastest), falling
  back to the cheaper of a DP over capacities or a DP over values when
  the frontier grows large.

The DPs use list comprehensions plus `map(max, ...)` / `map(min, ...)`
so the inner work runs at C speed, and zero-weight items, zero-value
items and items heavier than the capacity are filtered out up front.

## Local check

The public examples in the kit pass 4/4 (`ex1-brief`, `ex2-brief`,
`ex3-edges`, `p1-practice`), the practice file in ~0.1s against its
1.6s cap, and 3,400+ randomized cases agree with brute force and with
independent DP references.

## License

0BSD — see [LICENSE](LICENSE).
