# Knapsack Blitz — exact 0/1 knapsack, packed-lane fast

[![make.fun](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313?ref=wndavenznchole)
[![rank](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/wandavenus/knapsack-blitz/rank.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313?ref=wndavenznchole)
[![reward](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/wandavenus/knapsack-blitz/reward.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313?ref=wndavenznchole)

An exact Python 3.13 solver for make.fun's
[0/1 Knapsack Blitz](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313?ref=wndavenznchole),
where every case is cheap under at least one of four bounds and the
fastest correct program wins.

## Method dispatch

- **Everything fits** — answer is the total value, no DP at all.
- **Capacity DP, packed lanes** — one lane per capacity inside a single
  big integer; each item is one shift, one add, and a SWAR lane-wise
  maximum, all in C. Lane width adapts to the total value, and equal
  weights keep only the copies that can ever fit.
- **Value DP, packed lanes** — the mirror image for tiny values and
  astronomical weights: lanes hold minimum weights, lane-wise minimum.
- **Pareto frontier** — for at most thirty usable items, the list of
  (weight, value) pairs no other pair beats, merged item by item;
  meet-in-the-middle with binary search is the fallback if the
  frontier ever balloons.

Parsing is a single `map(int, data.split())`, the only imports are
`os` and `bisect`, and the program exits with `os._exit` once the
answers are written.
