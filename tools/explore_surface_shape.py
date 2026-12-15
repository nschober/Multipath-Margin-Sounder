#!/usr/bin/env python3
"""Reproduce the common-mode-cancelled RSSI surface exploration.

For a complete 16-profile sweep, subtract the sweep's median RSSI from each
profile RSSI. This cancels an approximately common link-level offset. It is an
exploratory diagnostic, not a motion decision rule.
"""
import argparse
import importlib.util
import math
import statistics

spec = importlib.util.spec_from_file_location("comparison", "tools/compare_exp001.py")
comparison = importlib.util.module_from_spec(spec)
spec.loader.exec_module(comparison)


def complete_cycles(rows):
    cycles = {}
    for row in rows:
        if row["quality"] == "GOOD":
            cycles.setdefault(row["condition"] // 16, {})[row["profile"]] = row
    return {cycle: items for cycle, items in cycles.items() if len(items) == 16}


def shaped(rows):
    values = []
    for cycle, items in complete_cycles(rows).items():
        center = statistics.median(item["rssi_median"] for item in items.values())
        for profile, item in items.items():
            values.append((cycle, profile, item["rssi_median"] - center))
    return values


def references(values):
    result = {}
    for profile in range(16):
        profile_values = [value for _, candidate, value in values if candidate == profile]
        median = statistics.median(profile_values)
        mad = statistics.median(abs(value - median) for value in profile_values)
        result[profile] = (median, max(1.4826 * mad, 1.0))
    return result


def cycle_scores(rows, reference):
    grouped = {}
    for cycle, profile, value in shaped(rows):
        median, scale = reference[profile]
        grouped.setdefault(cycle, []).append(min(abs(value - median) / scale, 8.0))
    return [math.sqrt(sum(value * value for value in values) / len(values))
            for values in grouped.values()]


def report(name, scores):
    scores.sort()
    def percentile(fraction):
        return scores[max(0, math.ceil(fraction * len(scores)) - 1)]
    print(f"{name}: cycles={len(scores)} median={statistics.median(scores):.6f} "
          f"p95={percentile(.95):.6f} p99={percentile(.99):.6f} max={scores[-1]:.6f}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--baseline-tx", required=True)
    parser.add_argument("--baseline-rx", required=True)
    parser.add_argument("--movement-tx", required=True)
    parser.add_argument("--movement-rx", required=True)
    parser.add_argument("--empty-tx", required=True)
    parser.add_argument("--empty-rx", required=True)
    args = parser.parse_args()
    baseline = comparison.rows(args.baseline_tx, args.baseline_rx)
    ref = references(shaped(baseline))
    report("baseline", cycle_scores(baseline, ref))
    report("movement", cycle_scores(comparison.rows(args.movement_tx, args.movement_rx), ref))
    report("empty_control", cycle_scores(comparison.rows(args.empty_tx, args.empty_rx), ref))


if __name__ == "__main__":
    main()
