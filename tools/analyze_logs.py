#!/usr/bin/env python3
"""Offline EXP-001 analysis; Python standard library only.

Usage:
  analyze_logs.py --tx node_a.log --rx node_b.log --manifest trial.json --out out/

Manifest example:
{
  "windows": [
    {"label":"empty_train", "start_us":0, "end_us":60000000, "kind":"empty"},
    {"label":"moving", "start_us":60000000, "end_us":360000000, "kind":"motion"}
  ]
}
Times are Node-B RX local microseconds. TX and RX are joined by condition and
sequence, so clock synchronization is deliberately not required.
"""
import argparse
import csv
import json
import math
import statistics
from collections import defaultdict
from pathlib import Path

EPS = 1e-6

def parse_tx(path):
    sent, callbacks = {}, {}
    with open(path, encoding="utf-8", errors="replace") as fh:
        for row in csv.reader(fh):
            if not row:
                continue
            if row[0] == "TX" and len(row) == 7:
                _, t, cond, seq, rate, power, result = row
                sent[(int(cond), int(seq))] = {"tx_us": int(t), "rate": rate,
                                                "power": int(power), "result": result}
            elif row[0] == "SUMMARY" and len(row) == 5:
                _, t, cond, ok, fail = row
                callbacks[int(cond)] = {"tx_us": int(t), "ok": int(ok), "fail": int(fail)}
    return sent, callbacks

def parse_rx(path):
    received = {}
    with open(path, encoding="utf-8", errors="replace") as fh:
        for row in csv.reader(fh):
            if row and row[0] == "RX" and len(row) == 8:
                _, t, cond, seq, rate_id, power, rssi, noise = row
                received[(int(cond), int(seq))] = {"rx_us": int(t), "rate_id": int(rate_id),
                    "power": int(power), "rssi": int(rssi), "noise": int(noise)}
    return received

def median_mad(values):
    if not values:
        return None, None
    mid = statistics.median(values)
    return mid, statistics.median(abs(v - mid) for v in values)

def profile_id(condition):
    return condition % 16

def load_windows(path):
    return json.loads(Path(path).read_text(encoding="utf-8")).get("windows", [])

def label_for(rx_us, windows):
    for w in windows:
        if int(w["start_us"]) <= rx_us < int(w["end_us"]):
            return w["label"], w.get("kind", "unknown")
    return "unlabeled", "unknown"

def robust_score(features, baseline):
    z = []
    for key, value in features.items():
        ref = baseline.get(key)
        if value is None or not ref:
            continue
        med, mad = ref
        z.append(min(abs(value - med) / (1.4826 * mad + EPS), 8.0))
    return math.sqrt(sum(v * v for v in z) / len(z)) if z else None

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tx", required=True)
    ap.add_argument("--rx", required=True)
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    sent, callbacks = parse_tx(args.tx)
    received = parse_rx(args.rx)
    windows = load_windows(args.manifest)
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)

    by_condition = defaultdict(lambda: {"sent": [], "rx": []})
    for key, tx in sent.items():
        by_condition[key[0]]["sent"].append((key, tx))
    for key, rx in received.items():
        by_condition[key[0]]["rx"].append((key, rx))

    rows = []
    for cond, group in sorted(by_condition.items()):
        rxs = [v for _, v in group["rx"]]
        attempts = len(group["sent"])
        got = len({key for key, _ in group["rx"] if key in sent})
        first_time = min((v["rx_us"] for v in rxs), default=None)
        label, kind = label_for(first_time, windows) if first_time is not None else ("unavailable", "unavailable")
        rssi, rssi_mad = median_mad([v["rssi"] for v in rxs])
        noise, _ = median_mad([v["noise"] for v in rxs])
        cb = callbacks.get(cond, {})
        rows.append({"condition": cond, "profile": profile_id(cond), "label": label, "kind": kind,
            "rx_start_us": first_time, "attempted": attempts, "received": got,
            "pdr": (got / attempts) if attempts else None, "rssi_median": rssi,
            "rssi_mad": rssi_mad, "noise_median": noise, "callback_ok": cb.get("ok"),
            "callback_fail": cb.get("fail")})

    train = [r for r in rows if r["label"] == "empty_train" and r["pdr"] is not None]
    baseline_values = defaultdict(list)
    for r in train:
        for feature in ("pdr", "rssi_median", "rssi_mad", "noise_median"):
            if r[feature] is not None:
                baseline_values[(r["profile"], feature)].append(r[feature])
    baseline = {k: median_mad(v) for k, v in baseline_values.items()}
    for r in rows:
        features = {feature: r[feature] for feature in ("pdr", "rssi_median", "rssi_mad", "noise_median")}
        mapped = {(r["profile"], feature): value for feature, value in features.items()}
        r["score"] = robust_score(mapped, baseline)
        r["quality"] = "GOOD" if r["attempted"] >= 8 and r["received"] >= 4 else "UNAVAILABLE"

    fields = list(rows[0].keys()) if rows else []
    with (out / "windows.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields); w.writeheader(); w.writerows(rows)
    empty_scores = [r["score"] for r in rows if r["label"] == "empty_train" and r["score"] is not None]
    threshold = sorted(empty_scores)[max(0, math.ceil(0.99 * len(empty_scores)) - 1)] if empty_scores else None
    summary = {"input": {"tx": args.tx, "rx": args.rx, "manifest": args.manifest},
               "conditions": len(rows), "baseline_conditions": len(train),
               "threshold_99pct_empty_train": threshold,
               "warning": "Scores are exploratory. Evaluate thresholds only on held-out recordings."}
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))

if __name__ == "__main__":
    main()
