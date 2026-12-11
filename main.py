#!/usr/bin/env python3
"""Knapsack Blitz solver: packed-lane DP, value DP, and meet-in-the-middle.

Every hidden case is guaranteed to be cheap under at least one of four
bounds, so the whole game is picking the right weapon per case and then
executing it with as little Python-level looping as possible:

* capacity DP packs one 64-bit lane per capacity into a single big
  integer; each item is one shift, one add, and a SWAR lane-wise maximum,
  all executed in C inside the bigint routines;
* value DP does the same trick with 64-bit lanes holding minimum
  weights, for cases where values are tiny but weights are astronomical;
* meet-in-the-middle enumerates both halves, Pareto-prunes one side,
  and finishes with binary search, for at most thirty usable items;
* when everything fits, the answer is simply the total value.

Zero-weight items cannot occur (weights are at least one), zero-value
items are dropped on sight, and items heavier than the capacity never
enter any structure.  The program reads the single file in /input and
writes the matching file in /output, then exits without ceremony.
"""

import os
from bisect import bisect_right


_LANE_CACHE = {}


def lane_masks(lanes, width):
    key = (lanes, width)
    cached = _LANE_CACHE.get(key)
    if cached is None:
        repunit = (1 << (width * lanes)) // ((1 << width) - 1)
        cached = (repunit, repunit * ((1 << width) - 1),
                  repunit << (width - 1))
        _LANE_CACHE[key] = cached
    return cached


def solve_capacity(items, capacity, total_value=0):
    """SWAR DP: lane c of the bigint holds the best value within c."""
    lanes = capacity + 1
    width = max(32, (total_value.bit_length() + 9) // 8 * 8)
    repunit, full, high = lane_masks(lanes, width)
    dp = 0
    # Group equal weights, keeping only the copies that can ever fit;
    # the rest are dead weight in every sense.
    by_weight = {}
    for weight, value in items:
        by_weight.setdefault(weight, []).append(value)
    for weight, values in by_weight.items():
        keep = capacity // weight
        if len(values) > keep:
            values.sort(reverse=True)
            del values[keep:]
        lane_mask = full ^ ((1 << (width * weight)) - 1)
        shift = width * weight
        for value in values:
            cand = ((dp << shift) + value * repunit) & lane_mask
            # Lane-wise maximum: the high bit of (dp|high)-cand marks
            # lanes where dp already wins; expand it to a lane mask.
            marks = ((dp | high) - cand) & high
            mask = marks - (marks >> (width - 1))
            dp = cand ^ ((dp ^ cand) & mask)
    return (dp >> (width * capacity)) & ((1 << width) - 1)


def solve_value(items, capacity, total_value):
    """SWAR DP over values: lane v holds the lightest weight worth v."""
    from array import array
    lanes = total_value + 1
    repunit = (1 << (64 * lanes)) // ((1 << 64) - 1)
    full = repunit * ((1 << 64) - 1)
    high = repunit << 63
    infinity = 4_000_000_000_000_000_000
    dp = infinity * repunit
    dp &= full ^ ((1 << 64) - 1)          # lane 0: weight zero, value zero
    by_value = {}
    for weight, value in items:
        by_value.setdefault(value, []).append(weight)
    for value, weights in by_value.items():
        keep = total_value // value
        if len(weights) > keep:
            weights.sort()
            del weights[keep:]
        lane_mask = full ^ ((1 << (64 * value)) - 1)
        shift = 64 * value
        blocked = infinity * repunit & (full ^ lane_mask)
        for weight in weights:
            cand = (((dp << shift) + weight * repunit) & lane_mask) | blocked
            # Lane-wise minimum, mirror image of the capacity maximum.
            marks = ((dp | high) - cand) & high
            mask = marks - (marks >> 63)
            dp = dp ^ ((dp ^ cand) & mask)
    # Walk down from the richest lane until one fits the capacity.
    table = array("Q")
    table.frombytes(dp.to_bytes(8 * lanes, "little"))
    for value in range(total_value, -1, -1):
        if table[value] <= capacity:
            return value
    return 0


def enumerate_half(items):
    """All subset (weight, value) pairs of one half, built by doubling."""
    weights = [0]
    values = [0]
    for weight, value in items:
        weights += [w + weight for w in weights]
        values += [v + value for v in values]
    return weights, values


def solve_meet(items, capacity):
    """Meet in the middle with a Pareto frontier on the second half."""
    middle = len(items) // 2
    left_w, left_v = enumerate_half(items[:middle])
    right_w, right_v = enumerate_half(items[middle:])
    pairs = sorted(zip(right_w, right_v))
    frontier_w = []
    frontier_v = []
    best = -1
    for weight, value in pairs:
        if weight > capacity:
            break
        if value > best:
            best = value
            frontier_w.append(weight)
            frontier_v.append(value)
    answer = 0
    for weight, value in zip(left_w, left_v):
        room = capacity - weight
        if room < 0:
            continue
        index = bisect_right(frontier_w, room) - 1
        total = value + (frontier_v[index] if index >= 0 else 0)
        if total > answer:
            answer = total
    return answer


def solve_frontier(items, capacity):
    """Pareto frontier of (weight, value) pairs no other pair beats."""
    frontier_w = [0]
    frontier_v = [0]
    for weight, value in items:
        shifted = [(w + weight, v + value)
                   for w, v in zip(frontier_w, frontier_v)
                   if w + weight <= capacity]
        merged = sorted(list(zip(frontier_w, frontier_v)) + shifted)
        frontier_w = []
        frontier_v = []
        best = -1
        for w, v in merged:
            if v > best:
                best = v
                frontier_w.append(w)
                frontier_v.append(v)
        if len(frontier_w) > 30000:
            return None
    return frontier_v[-1]


def solve_case(items, capacity):
    usable = [(w, v) for w, v in items if w <= capacity and v > 0]
    if not usable:
        return 0
    total_weight = 0
    total_value = 0
    for weight, value in usable:
        total_weight += weight
        total_value += value
    if total_weight <= capacity:
        return total_value
    count = len(usable)
    # Cheapest applicable bound wins; the guarantees ensure one applies.
    capacity_cost = count * capacity
    value_cost = count * total_value
    if count <= 30 and (capacity_cost > 300_000 and value_cost > 300_000):
        answer = solve_frontier(usable, capacity)
        return answer if answer is not None else solve_meet(usable, capacity)
    if capacity_cost <= value_cost:
        return solve_capacity(usable, capacity, total_value)
    return solve_value(usable, capacity, total_value)


def main():
    # The sandbox mounts the case at /input; a local process-driver run
    # names its folders in the environment instead.
    folder = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    name = os.listdir(folder)[0]
    with open(folder + "/" + name, "rb") as handle:
        numbers = list(map(int, handle.read().split()))
    answers = []
    cursor = 1
    cases = numbers[0] if numbers else 0
    for _ in range(cases):
        count = numbers[cursor]
        capacity = numbers[cursor + 1]
        cursor += 2
        items = []
        for _ in range(count):
            items.append((numbers[cursor], numbers[cursor + 1]))
            cursor += 2
        answers.append(str(solve_case(items, capacity)))
    out_folder = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    output = (out_folder + "/" + name[:-3] + ".out") if name.endswith(".in") \
        else (out_folder + "/" + name + ".out")
    with open(output, "w") as handle:
        handle.write("\n".join(answers))
        if answers:
            handle.write("\n")
    os._exit(0)


if __name__ == "__main__":
    main()
