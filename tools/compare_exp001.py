#!/usr/bin/env python3
"""Compare one held-out EXP-001 run against a separate empty-training run.

This deliberately derives profile-specific reference statistics and a threshold
from the baseline only. It reports condition-level separation, not detection
rate or delay: those require independently recorded movement-event times.
"""
import argparse
import csv
import json
import math
import statistics
from collections import defaultdict
from pathlib import Path

CAP_Z = 8.0
FEATURES = ("pdr", "rssi_median", "rssi_mad", "noise_median")
# Quantization floors prevent a zero baseline MAD from pretending to be infinite
# precision. They are measurement-resolution safeguards, not tuned thresholds.
SCALE_FLOOR = {"pdr": 1 / 12, "rssi_median": 1.0,
               "rssi_mad": 0.5, "noise_median": 1.0}


def parse_tx(path):
    sent = {}
    with open(path, encoding="utf-8", errors="replace") as fh:
        for row in csv.reader(fh):
            if len(row) == 7 and row[0] == "TX":
                _, timestamp, condition, sequence, rate, power, result = row
                sent[(int(condition), int(sequence))] = {
                    "timestamp": int(timestamp), "rate": rate,
                    "power": int(power), "result": result.strip(),
                }
    return sent


def parse_rx(path):
    received = {}
    with open(path, encoding="utf-8", errors="replace") as fh:
        for row in csv.reader(fh):
            if len(row) == 8 and row[0] == "RX":
                _, timestamp, condition, sequence, rate_id, power, rssi, noise = row
                received[(int(condition), int(sequence))] = {
                    "timestamp": int(timestamp), "rate_id": int(rate_id),
                    "power": int(power), "rssi": int(rssi), "noise": int(noise),
                }
    return received


def median_mad(values):
    if not values:
        return None, None
    middle = statistics.median(values)
    return middle, statistics.median(abs(value - middle) for value in values)


def rows(tx_path, rx_path):
    sent, received = parse_tx(tx_path), parse_rx(rx_path)
    grouped = defaultdict(list)
    for key, tx in sent.items():
        grouped[key[0]].append((key, tx))
    result = []
    for condition, attempts in sorted(grouped.items()):
        matched = [received[key] for key, _ in attempts if key in received]
        rssi, rssi_mad = median_mad([sample["rssi"] for sample in matched])
        noise, _ = median_mad([sample["noise"] for sample in matched])
        result.append({
            "condition": condition, "profile": condition % 16,
            "attempted": len(attempts), "received": len(matched),
            "pdr": len(matched) / len(attempts) if attempts else None,
            "rssi_median": rssi, "rssi_mad": rssi_mad,
            "noise_median": noise,
            "quality": "GOOD" if len(attempts) >= 8 and len(matched) >= 4 else "UNAVAILABLE",
        })
    return result


def reference(rows_for_profile):
    stats = {}
    for feature in FEATURES:
        values = [row[feature] for row in rows_for_profile if row[feature] is not None]
        stats[feature] = median_mad(values)
    return stats


def score(row, stats):
    z = []
    for feature in FEATURES:
        value = row[feature]
        median, mad = stats[feature]
        if value is None or median is None:
            continue
        scale = max(1.4826 * mad, SCALE_FLOOR[feature])
        z.append(min(abs(value - median) / scale, CAP_Z))
    return math.sqrt(sum(value * value for value in z) / len(z)) if z else None


def leave_one_out_scores(baseline):
    by_profile = defaultdict(list)
    for row in baseline:
        if row["quality"] == "GOOD":
            by_profile[row["profile"]].append(row)
    scores = []
    for profile_rows in by_profile.values():
        for index, row in enumerate(profile_rows):
            others = profile_rows[:index] + profile_rows[index + 1:]
            if len(others) >= 3:
                value = score(row, reference(others))
                if value is not None:
                    scores.append(value)
    return scores, {profile: reference(items) for profile, items in by_profile.items()}


def percentile(values, fraction):
    if not values:
        return None
    ordered = sorted(values)
    return ordered[max(0, math.ceil(fraction * len(ordered)) - 1)]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--baseline-tx", required=True)
    parser.add_argument("--baseline-rx", required=True)
    parser.add_argument("--test-tx", required=True)
    parser.add_argument("--test-rx", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    baseline = rows(args.baseline_tx, args.baseline_rx)
    test = rows(args.test_tx, args.test_rx)
    baseline_scores, stats = leave_one_out_scores(baseline)
    threshold = percentile(baseline_scores, 0.99)
    for row in test:
        row["score"] = score(row, stats[row["profile"]]) if (
            row["quality"] == "GOOD" and row["profile"] in stats) else None
        row["above_baseline_99pct"] = row["score"] is not None and threshold is not None and row["score"] > threshold

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    fields = list(test[0]) if test else []
    with (out / "conditions.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        writer.writerows(test)
    usable = [row for row in test if row["score"] is not None]
    summary = {
        "baseline_good_conditions": sum(row["quality"] == "GOOD" for row in baseline),
        "baseline_leave_one_out_score_99pct": threshold,
        "test_conditions": len(test),
        "test_good_conditions": len(usable),
        "test_score_median": statistics.median([row["score"] for row in usable]) if usable else None,
        "test_score_max": max([row["score"] for row in usable], default=None),
        "test_conditions_above_baseline_99pct": sum(row["above_baseline_99pct"] for row in usable),
        "warning": "Condition scores are correlated profile features, not independent votes. Event timestamps are required for detection rate and delay."
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
