#!/usr/bin/env python3
"""Generate a fictional enterprise network dataset with scripted (ground-truth) incidents.

    python tools/generate_dataset.py                 # writes datasets/acme_corp.csv + _incidents.json
    python tools/generate_dataset.py --seed 7 --ticks 1200

Edit DEVICES / INCIDENTS below to design your own environment.
"""
import argparse
import csv
import json
import random
from pathlib import Path

# (name, group, typical latency ms)
DEVICES = [
    ("Core Switch A", "HQ Campus", 1.2), ("Core Switch B", "HQ Campus", 1.3),
    ("Distribution Switch", "HQ Campus", 1.8), ("Edge Firewall", "HQ Campus", 2.5),
    ("Wi-Fi Controller", "HQ Campus", 4), ("DHCP Server", "HQ Campus", 3), ("VoIP Gateway", "HQ Campus", 5),
    ("DB Primary", "Data Center", 6), ("DB Replica", "Data Center", 7), ("App Tier LB", "Data Center", 5),
    ("Storage Array", "Data Center", 4), ("Auth / LDAP", "Data Center", 8),
    ("Internal DNS", "Data Center", 3), ("Backup Server", "Data Center", 9),
    ("Pune Branch VPN", "Branch Offices", 24), ("London Branch VPN", "Branch Offices", 85),
    ("Singapore Branch VPN", "Branch Offices", 60), ("NYC Branch VPN", "Branch Offices", 28),
    ("Sydney Branch VPN", "Branch Offices", 210),
    ("AWS VPC Gateway", "Cloud", 22), ("Azure ExpressRoute", "Cloud", 30), ("GCP Interconnect", "Cloud", 26),
    ("CDN Edge", "Cloud", 14), ("SaaS Gateway", "Cloud", 40),
    ("ISP-1 Uplink", "WAN & Internet", 12), ("ISP-2 Uplink", "WAN & Internet", 15),
    ("MPLS Backbone", "WAN & Internet", 35), ("SD-WAN Controller", "WAN & Internet", 18),
    ("Public DNS Resolver", "WAN & Internet", 11),
]

# (start_tick, duration_ticks, device, kind)   kinds: outage | latency | loss | flap
INCIDENTS = [
    (60, 25, "ISP-1 Uplink", "outage"),              # ISP failure ...
    (62, 40, "London Branch VPN", "latency"),        # ... drags branch VPNs (correlated)
    (62, 40, "Singapore Branch VPN", "latency"),
    (150, 40, "DB Primary", "latency"),
    (220, 50, "Core Switch A", "loss"),
    (300, 30, "Wi-Fi Controller", "flap"),
    (380, 60, "Azure ExpressRoute", "outage"),
    (470, 40, "Storage Array", "latency"),
    (540, 50, "Auth / LDAP", "loss"),
    (640, 30, "CDN Edge", "outage"),
]


def generate(ticks=800, seed=42):
    rng = random.Random(seed)
    consec = {n: 0 for n, _, _ in DEVICES}
    rows = []
    for tick in range(ticks):
        for name, group, base in DEVICES:
            inc = next((i for i in INCIDENTS if i[2] == name and i[0] <= tick < i[0] + i[1]), None)
            kind = inc[3] if inc else None
            ms, ok = max(0.4, rng.gauss(base, base * 0.06 + 0.3)), True
            if kind == "outage":
                ok = False
            elif kind == "loss":
                ok = not (consec[name] < 2 and rng.random() < 0.35)   # intermittent: never 3 in a row
            elif kind == "flap":
                ok = (tick - inc[0]) % 2 == 1
            elif kind == "latency":
                ms = ms * rng.uniform(6, 10) + 20
            consec[name] = 0 if ok else consec[name] + 1
            rows.append((tick, name, group, 1 if ok else 0, round(ms, 2) if ok else ""))
    return rows


def main():
    root = Path(__file__).resolve().parent.parent / "datasets"
    p = argparse.ArgumentParser()
    p.add_argument("--ticks", type=int, default=800)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--out", default=str(root / "acme_corp"))
    a = p.parse_args()
    rows = generate(a.ticks, a.seed)
    with open(a.out + ".csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["tick", "target", "group", "ok", "latency_ms"])
        w.writerows(rows)
    with open(a.out + "_incidents.json", "w") as f:
        json.dump([{"start_tick": s, "end_tick": s + d, "device": dev, "kind": k}
                   for s, d, dev, k in INCIDENTS], f, indent=2)
    print("wrote %s.csv (%d rows, %d devices) and ground truth for %d incidents"
          % (a.out, len(rows), len(DEVICES), len(INCIDENTS)))


if __name__ == "__main__":
    main()
