# How long does a "measured" mask stay valid?

GEBCO's Type Identifier (TID) grid labels every 15″ cell as directly measured (codes 10-17) or not. The label belongs
to one release. `pipeline/mask_retention.py` counts, for every pair of releases, how much of the area labelled as
measured in one is still labelled so in the other (exact spherical areas, world ocean without areas not connected to it).

| Mask from | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|
| 2019 | 89.7 | 94.5 | 95.9 | 94.1 | 96.4 | 96.7 | 95.8 |
| 2020 | – | 93.8 | 95.5 | 93.1 | 95.6 | 96.0 | 95.3 |
| 2021 | – | – | 97.4 | 94.6 | 97.5 | 97.8 | 96.8 |
| 2022 | – | – | – | 95.1 | 97.4 | 97.4 | 96.2 |
| 2023 | – | – | – | – | 98.1 | 98.0 | 96.7 |
| 2024 | – | – | – | – | – | 99.3 | 97.3 |
| 2025 | – | – | – | – | – | – | 97.7 |

- **Most re-coding is temporary.** 20.3 million km² left the measured codes between 2019 and 2026; 60 % of that area had
  returned by 2026. Of the area newly coded as measured, 14 % had been measured in an earlier release (39 % in GEBCO_2024).
- **Regions differ.** North of 65° N, only 66.9 % of the GEBCO_2020 mask was still measured in GEBCO_2021.
- A cell missing from one release but measured before and after it should not be read as unsurveyed.

Check: the measured area of every release equals `measured_area_excluding_inland_km2` in
`dataset/tables/global_by_release.csv`. Results: `docs/ihr/mask_retention.json`; all derived numbers are recomputed by
`docs/ihr/numbers.py`; figures by `docs/ihr/figures.py`.
