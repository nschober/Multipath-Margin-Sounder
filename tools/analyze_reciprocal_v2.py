#!/usr/bin/env python3
"""Extract direction-aware condition features from reciprocal-v2 UART logs.

This is an observability/quality tool. It does not label movement or declare a
detector decision; a separate calibration and held-out evaluation are required.
"""
import argparse
import csv
import json
import statistics
from collections import defaultdict
from pathlib import Path


def median_mad(values):
    if not values:
        return None, None
    med = statistics.median(values)
    return med, statistics.median(abs(value - med) for value in values)


def parse(path):
    tx, rx = {}, {}
    with open(path, encoding="utf-8", errors="replace") as handle:
        for row in csv.reader(handle):
            if len(row) == 8 and row[0] == "TX" and row[1] in ("AB", "BA"):
                _, direction, timestamp, condition, sequence, rate, power, result = row
                tx[(direction, int(condition), int(sequence))] = {
                    "time_us": int(timestamp), "rate": rate, "power": int(power),
                    "result": result.strip(),
                }
            elif len(row) == 9 and row[0] == "RX" and row[1] in ("AB", "BA"):
                _, direction, timestamp, condition, sequence, rate_id, power, rssi, noise = row
                rx[(direction, int(condition), int(sequence))] = {
                    "time_us": int(timestamp), "rate_id": int(rate_id), "power": int(power),
                    "rssi": int(rssi), "noise": int(noise),
                }
    return tx, rx


def load(node_a, node_b):
    a_tx, a_rx = parse(node_a)
    b_tx, b_rx = parse(node_b)
    # A is authoritative for AB send/BA receive; B for AB receive/BA send.
    return a_tx, b_rx, b_tx, a_rx


def make_rows(node_a, node_b):
    ab_tx, ab_rx, ba_tx, ba_rx = load(node_a, node_b)
    groups = defaultdict(list)
    for direction, condition, sequence in ab_tx:
        groups[condition].append(sequence)
    rows = []
    for condition, sequences in sorted(groups.items()):
        ab_received, ba_sent, ba_received, common, asymmetry, noises = [], [], [], [], [], []
        for sequence in sequences:
            key_ab = ("AB", condition, sequence)
            key_ba = ("BA", condition, sequence)
            forward = ab_rx.get(key_ab)
            reverse_sent = ba_tx.get(key_ba)
            reverse = ba_rx.get(key_ba)
            if forward:
                ab_received.append(forward["rssi"])
                noises.append(forward["noise"])
            if reverse_sent:
                ba_sent.append(sequence)
            if reverse:
                ba_received.append(reverse["rssi"])
                noises.append(reverse["noise"])
            if forward and reverse:
                common.append((forward["rssi"] + reverse["rssi"]) / 2.0)
                asymmetry.append(forward["rssi"] - reverse["rssi"])
        ab_rssi, ab_mad = median_mad(ab_received)
        ba_rssi, ba_mad = median_mad(ba_received)
        common_med, common_mad = median_mad(common)
        asym_med, asym_mad = median_mad(asymmetry)
        noise_med, _ = median_mad(noises)
        attempted = len(sequences)
        row = {
            "condition": condition, "profile": condition % 16,
            "attempted_ab": attempted, "received_ab": len(ab_received),
            "sent_ba": len(ba_sent), "received_ba": len(ba_received),
            "pdr_ab": len(ab_received) / attempted if attempted else None,
            "pdr_ba": len(ba_received) / attempted if attempted else None,
            "rssi_ab_median": ab_rssi, "rssi_ab_mad": ab_mad,
            "rssi_ba_median": ba_rssi, "rssi_ba_mad": ba_mad,
            "common_rssi_median": common_med, "common_rssi_mad": common_mad,
            "asymmetry_median": asym_med, "asymmetry_mad": asym_mad,
            "noise_median": noise_med,
        }
        row["quality"] = "GOOD" if min(attempted, len(ab_received), len(ba_sent), len(ba_received)) >= 8 else "UNAVAILABLE"
        rows.append(row)
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--node-a", required=True)
    parser.add_argument("--node-b", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    rows = make_rows(args.node_a, args.node_b)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    fields = list(rows[0]) if rows else []
    with (out / "conditions.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    good = [row for row in rows if row["quality"] == "GOOD"]
    summary = {
        "conditions": len(rows), "good_conditions": len(good),
        "mean_pdr_ab": statistics.mean(row["pdr_ab"] for row in good) if good else None,
        "mean_pdr_ba": statistics.mean(row["pdr_ba"] for row in good) if good else None,
        "warning": "Common-mode and asymmetry features require a separate baseline and held-out controls before use in a motion decision.",
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
