"""How long does a GEBCO "measured" mask stay valid?

For every pair of releases (a, b), the area coded as directly measured (TID 10-17) in release a that is still coded
as measured in release b, read from the published per-cell record (dataset/build/seafloor_measured_record_2019_2026.nc,
variable measured_release_flags, bit k = GEBCO_(2019+k)).

Answers: a study that took GEBCO_<a> TID 10-17 as its mask of measured seafloor; how much of that mask is no longer
coded as measured in a later release? Reported for the world ocean (inland_below_sea_level == 0) and, separately,
north of 65 N and south of 60 S, where re-coding is most frequent.

Areas: exact spherical cell areas from lat_bnds (authalic radius 6371.0072 km), as in pipeline/history.py.

Usage: python pipeline/mask_retention.py [path/to/record.nc] [out.json]
Default output: data/derived/mask_retention.json
"""
from __future__ import annotations

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
NC = ROOT / "dataset/build/seafloor_measured_record_2019_2026.nc"
OUT = ROOT / "data/derived/mask_retention.json"
R_KM = 6371.0072
YEARS = list(range(2019, 2027))
NY = len(YEARS)
STRIP = 720  # rows per read, the file's chunk height
REGIONS = {"world_ocean": (-90.0, 90.0), "north_of_65N": (65.0, 90.0), "south_of_60S": (-90.0, -60.0)}


def pair_areas(flags: np.ndarray, area_row: np.ndarray) -> np.ndarray:
    """both[a, b] = area (km2) of cells with bit a and bit b set. flags: (rows, cols) int16, area_row: (rows,)."""
    both = np.zeros((NY, NY))
    bits = [(flags >> k) & 1 for k in range(NY)]
    for a in range(NY):
        if not bits[a].any():
            continue
        for b in range(a, NY):
            per_row = (bits[a] & bits[b]).sum(axis=1, dtype=np.int64)
            both[a, b] = both[b, a] = float(per_row @ area_row)
    return both


def strip_areas(job: tuple[str, int]) -> dict[str, np.ndarray]:
    """Pair areas per region for one strip of STRIP rows (each worker opens the file itself)."""
    import netCDF4

    nc, r0 = job
    acc = {name: np.zeros((NY, NY)) for name in REGIONS}
    with netCDF4.Dataset(nc) as ds:
        lat_c = np.asarray(ds["lat"][r0:r0 + STRIP])
        lat_b = np.asarray(ds["lat_bnds"][r0:r0 + STRIP])
        lon_b = np.asarray(ds["lon_bnds"][0])
        dlon = np.radians(abs(float(lon_b[1] - lon_b[0])))
        area = R_KM**2 * dlon * np.abs(np.sin(np.radians(lat_b[:, 1])) - np.sin(np.radians(lat_b[:, 0])))
        flags = np.asarray(ds["measured_release_flags"][r0:r0 + STRIP, :], dtype=np.int16)
        flags[np.asarray(ds["inland_below_sea_level"][r0:r0 + STRIP, :]) == 1] = 0  # world ocean only
    for name, (lo, hi) in REGIONS.items():
        rows = (lat_c >= lo) & (lat_c < hi)
        if rows.any():
            acc[name] += pair_areas(flags[rows], area[rows])
    return acc


def main(nc: Path = NC, out: Path = OUT, workers: int = 8) -> dict:
    import netCDF4

    with netCDF4.Dataset(nc) as ds:
        nrow = ds["lat"].size
    jobs = [(str(nc), r0) for r0 in range(0, nrow, STRIP)]
    acc = {name: np.zeros((NY, NY)) for name in REGIONS}
    with ProcessPoolExecutor(workers) as pool:
        for k, part in enumerate(pool.map(strip_areas, jobs), 1):
            for name in REGIONS:
                acc[name] += part[name]
            print(f"strip {k}/{len(jobs)}", flush=True)

    result = {"years": YEARS, "definition": "retained[a][b] = area measured in a and in b / area measured in a",
              "source": Path(nc).name}
    for name, both in acc.items():
        meas = np.diag(both).copy()
        retained = np.divide(both, meas[:, None], out=np.zeros_like(both), where=meas[:, None] > 0)
        result[name] = {
            "measured_km2": [round(v, 3) for v in meas],
            "both_km2": [[round(v, 3) for v in row] for row in both],
            "retained_fraction": [[round(v, 6) for v in row] for row in retained],
            "lost_by_2026_km2": [round(meas[a] - both[a, NY - 1], 3) for a in range(NY)],
        }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=1))
    w = result["world_ocean"]
    for a, y in enumerate(YEARS):
        print(f"{y}: measured {w['measured_km2'][a] / 1e6:7.2f} M km2, still measured in 2026 "
              f"{100 * w['retained_fraction'][a][-1]:6.2f} %, next release "
              f"{100 * w['retained_fraction'][a][min(a + 1, NY - 1)]:6.2f} %")
    return result


if __name__ == "__main__":
    args = [Path(a) for a in sys.argv[1:]]
    main(*args)
