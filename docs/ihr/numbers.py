"""Recompute the derived numbers of the article on counting the measured seafloor and compare them with the text.

    python docs/ihr/numbers.py     # needs only the published tables and the two JSON files next to this script

Inputs: dataset/tables/*.csv, docs/ihr/mask_retention.json (pipeline/mask_retention.py),
docs/ihr/official_bracket.json (pipeline/official_bracket.py). Exit code 1 if any value differs from the text.
The depth-error numbers of Section 4.3 come from docs/blindtest.md and are not recomputed here.
"""
from __future__ import annotations

import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
TABLES = HERE.parents[1] / "dataset" / "tables"
bad = 0


def table(name: str) -> list[dict]:
    with open(TABLES / name, newline="") as f:
        return list(csv.DictReader(f))


def check(what: str, value: float, text: float, digits: int) -> None:
    global bad
    ok = abs(value - text) <= 0.5 * 10**-digits + 1e-9
    bad += not ok
    print(f"{'ok  ' if ok else 'DIFF'} {what}: computed {value:.{digits + 2}f}, text {text:.{digits}f}")


def f(row: dict, key: str) -> float:
    return float(row[key] or 0)


g = {int(r["release"]): r for r in table("global_by_release.csv")}
Y = sorted(g)
M = 1e6

for y, m, s, e, n, a, o in [
    (2019, 44.95, 12.43, 12.43, 0, 0, 15.0), (2020, 65.98, 18.24, 19.52, 25.65, 4.62, 19.0),
    (2021, 79.26, 21.91, 23.49, 17.35, 4.06, 20.6), (2022, 91.67, 25.35, 26.82, 14.48, 2.07, 23.4),
    (2023, 95.02, 26.27, 28.70, 7.83, 4.48, 24.9), (2024, 103.23, 28.54, 30.39, 10.00, 1.80, 26.1),
    (2025, 107.38, 29.69, 31.47, 4.92, 0.76, 27.3), (2026, 111.44, 30.81, 33.04, 6.57, 2.51, 28.7)]:
    r = g[y]
    check(f"{y} measured (M km2)", f(r, "measured_area_km2") / M, m, 2)
    check(f"{y} measured (%)", 100 * f(r, "measured_share_fraction"), s, 2)
    check(f"{y} ever measured (%)", 100 * f(r, "ever_measured_share_fraction"), e, 2)
    check(f"{y} new (M km2)", f(r, "new_vs_previous_km2") / M, n, 2)
    check(f"{y} re-coded away (M km2)", f(r, "recoded_away_vs_previous_km2") / M, a, 2)
    check(f"{y} official (%)", 100 * f(r, "official_seabed2030_share_fraction"), o, 1)

last = g[2026]
diff = {y: 100 * (f(g[y], "measured_share_fraction") - f(g[y], "official_seabed2030_share_fraction")) for y in Y}
check("TID minus official 2019", diff[2019], -2.6, 1)
check("TID minus official 2020", diff[2020], -0.8, 1)
check("TID minus official 2021-2026, min", min(diff[y] for y in Y[2:]), 1.3, 1)
check("TID minus official 2021-2026, max", max(diff[y] for y in Y[2:]), 2.4, 1)
check("inland effect 2026 (points)", 100 * (f(last, "measured_share_excluding_inland_fraction")
                                            - f(last, "measured_share_fraction")), 0.08, 2)

out = sum(f(g[y], "recoded_away_vs_previous_km2") for y in Y)
new = sum(f(g[y], "new_vs_previous_km2") for y in Y)
first = sum(f(g[y], "first_measured_area_km2") for y in Y[1:])
gone = f(last, "measured_earlier_not_in_this_release_km2")
check("sum new (M km2)", new / M, 86.8, 1)
check("sum re-coded away (M km2)", out / M, 20.3, 1)
check("net growth 2019-2026 (M km2)", (f(last, "measured_area_km2") - f(g[2019], "measured_area_km2")) / M, 66.5, 1)
check("not returned by 2026 (M km2)", gone / M, 8.05, 2)
check("not returned / ever measured (%)", 100 * gone / f(last, "ever_measured_area_km2"), 6.7, 1)
check("returned by 2026 (M km2)", (out - gone) / M, 12.2, 1)
check("returned, via entries (M km2)", (new - first) / M, 12.2, 1)
check("returned / re-coded away (%)", 100 * (out - gone) / out, 60, 0)
check("returns / newly coded (%)", 100 * (new - first) / new, 14, 0)
check("returns / newly coded, 2024 (%)", 100 * (1 - f(g[2024], "first_measured_area_km2")
                                                / f(g[2024], "new_vs_previous_km2")), 39, 0)
loss = [100 * f(g[y], "recoded_away_vs_previous_km2") / f(g[y - 1], "measured_area_km2") for y in Y[1:]]
check("loss per transition, min (%)", min(loss), 0.7, 1)
check("loss per transition, max (%)", max(loss), 10.3, 1)

dest: dict[str, float] = defaultdict(float)
for r in table("recoded_away_by_destination_tid.csv"):
    dest[r["destination_tid"]] += f(r, "area_km2")
    if (r["to_release"], r["destination_tid"]) == ("2020", "40"):
        check("2020 to code 40 (%)", 100 * f(r, "share_of_transition_fraction"), 56.7, 1)
    if (r["to_release"], r["destination_tid"]) == ("2021", "70"):
        check("2021 to code 70 (%)", 100 * f(r, "share_of_transition_fraction"), 37.7, 1)
tot = sum(dest.values())
for code, text in (("40", 48.5), ("70", 18.5), ("41", 18.0), ("44", 14.1)):
    check(f"to code {code} (%)", 100 * dest[code] / tot, text, 1)
check("to codes 44 and 70 (%)", 100 * (dest["44"] + dest["70"]) / tot, 32.6, 1)

lat = [r for r in table("by_latitude_band_by_release.csv") if r["release"] == "2026"]
north = [r for r in lat if float(r["lat_south_deg"]) >= 65]
south = [r for r in lat if float(r["lat_north_deg"]) <= -60]


def not_now(rows: list[dict]) -> float:
    ever = sum(f(r, "ever_measured_area_km2") for r in rows)
    return 100 * (ever - sum(f(r, "measured_area_km2") for r in rows)) / ever


check("north of 65 N, share of ocean (%)", 100 * sum(f(r, "ocean_area_km2") for r in north)
      / f(last, "ocean_area_km2"), 3.8, 1)
check("north of 65 N, ever but not 2026 (%)", not_now(north), 15.7, 1)
check("south of 60 S, ever but not 2026 (%)", not_now(south), 9.4, 1)

R = json.loads((HERE / "mask_retention.json").read_text())
ret = {k: [[100 * x for x in row] for row in R[k]["retained_fraction"]]
       for k in ("world_ocean", "north_of_65N", "south_of_60S")}
w = ret["world_ocean"]
TABLE2 = {2019: [89.7, 94.5, 95.9, 94.1, 96.4, 96.7, 95.8], 2020: [93.8, 95.5, 93.1, 95.6, 96.0, 95.3],
          2021: [97.4, 94.6, 97.5, 97.8, 96.8], 2022: [95.1, 97.4, 97.4, 96.2], 2023: [98.1, 98.0, 96.7],
          2024: [99.3, 97.3], 2025: [97.7]}
for a, vals in TABLE2.items():
    for k, v in enumerate(vals, 1):
        check(f"Table 2: {a} mask in {a + k}", w[a - 2019][a - 2019 + k], v, 1)
check("2026 column, min", min(w[i][7] for i in range(7)), 95.3, 1)
check("2026 column, max", max(w[i][7] for i in range(7)), 97.7, 1)
check("N65: 2020 mask in 2021", ret["north_of_65N"][1][2], 66.9, 1)
check("N65: 2020 mask in 2026", ret["north_of_65N"][1][7], 86.2, 1)
check("S60: 2019 mask in 2020", ret["south_of_60S"][0][1], 84.1, 1)
check("S60: 2019 mask in 2026", ret["south_of_60S"][0][7], 94.1, 1)

cs = table("cellsize_sensitivity_2026.csv")
glob = {r["variant"]: 100 * f(r, "measured_share_fraction") for r in cs if r["scope"] == "global"}
for v, text in (("native", 30.81), ("ew1_any", 31.12), ("ew1_majority", 30.60), ("ew2_any", 33.52),
                ("ew4_any", 37.65), ("ew2_majority", 29.98)):
    check(f"cell size {v} (%)", glob[v], text, 2)
check("native to 1853 m (points)", glob["ew4_any"] - glob["native"], 6.8, 1)
band = {(r["variant"], r["lat_south_deg"]): 100 * f(r, "measured_share_fraction") for r in cs if r["scope"] == "band"}
rise = {k[1]: band[("ew1_any", k[1])] - v for k, v in band.items() if k[0] == "native"}
top = max(rise, key=rise.get)
check("largest band rise (points)", rise[top], 5.7, 1)
check("its southern edge (deg N)", float(top), 65, 0)

B = json.loads((HERE / "official_bracket.json").read_text())["years"]
TABLE3 = {2019: (9.10, 12.28, 12.43), 2020: (12.19, 18.05, 18.24), 2021: (14.72, 21.61, 21.91),
          2022: (16.65, 24.95, 25.35), 2023: (17.62, 25.87, 26.27), 2024: (19.05, 27.97, 28.54),
          2025: (19.79, 29.01, 29.69), 2026: (20.38, 29.78, 30.81)}
for y, vals in TABLE3.items():
    for k, v in zip(("lower", "mixed", "upper"), vals):
        check(f"Table 3: {y} {k}", 100 * B[str(y)][k], v, 2)
pos = [100 * B[str(y)]["official_position_in_bracket"] for y in range(2021, 2027)]
check("official position, min (%)", min(pos), 74, 0)
check("official position, max (%)", max(pos), 84, 0)
check("codes 11 and 17 (%)", 100 * B["2026"]["multibeam_or_combination_share_of_measured"], 95.6, 1)
cls = {c["size_m"]: c for c in B["2026"]["by_target_class"]}
for size, k, text in ((100, "lower", 2.8), (100, "upper", 34.8), (400, "lower", 24.0), (400, "upper", 27.8),
                      (800, "lower", 44.3), (800, "upper", 44.3)):
    check(f"class {size} m {k} (%)", 100 * cls[size][f"{k}_share"], text, 1)
check("class 400 m, share of ocean (%)", 100 * cls[400]["ocean_km2"] / sum(c["ocean_km2"] for c in cls.values()), 72, 0)

print("all values agree with the text" if not bad else f"{bad} value(s) differ from the text")
sys.exit(bool(bad))
