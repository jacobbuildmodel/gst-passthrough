"""
05_verify.py - two separate jobs that must not be confused.

JOB 1 (pipeline validation). Pre-seam only. Year-on-year rates computed from this
file must reproduce the rates MTI printed contemporaneously on the 2019 base. Index
LEVELS will not match, because the bases differ. Percentage changes must, because
ip-e61 says the old series was linked in by a single scalar link factor, and a scalar
leaves percentage changes unchanged. If these fail, nothing downstream is usable.

JOB 2 (measuring the revision). Post-seam. A year-on-year rate for January 2024
spans the basket change, so the current file and the contemporaneous release SHOULD
disagree. The size of that disagreement is the reweighting effect on the published
number. It is not a pipeline error and must not be reported as one.

Corrected 9 December 2026. Job 2 used to subtract the printed, rounded 2.9 per cent,
which gave +0.21, and then divided that by the official 1.0 point GST figure ("21 per
cent of the entire official GST effect"). Both steps were wrong. The 2019-based rate
is now computed from the release's index levels (raw/cpi_2019base_all_items_releases.csv,
Table A.1), which gives 2.85 and a difference of 0.26. And the difference is a gap
between two vintages of the index, from new weights and new samples of items and
outlets (SingStat ip-e61); it is not a GST effect and is not compared with one. It is
about as large in other months of 2024, in both directions, which the job now prints.
"""
import pandas as pd

d = pd.read_csv("out/analysis.csv")
d["index"] = pd.to_numeric(d["index"], errors="coerce")
w = d.pivot_table(index="date", columns="series", values="index", aggfunc="first").sort_index()

def yoy(series, dt):
    y, m = int(dt[:4]), int(dt[5:])
    a, b = w[series].get(dt), w[series].get(f"{y-1}-{m:02d}")
    return None if (pd.isna(a) or pd.isna(b)) else 100 * (a / b - 1)

TOL = 0.06  # the release prints one decimal, so rounding alone permits 0.05

print("=" * 88)
print("JOB 1  PIPELINE VALIDATION, pre-seam only")
print("       source: MAS and MTI, Consumer Price Developments in January 2023, 23 Feb 2023")
print("=" * 88)
PRE = [("All Items", "2023-01", 6.6), ("Food", "2023-01", 8.1),
       ("Accommodation", "2023-01", 5.0)]
ok = True
for s, dt, pub in PRE:
    got = yoy(s, dt)
    if got is None:
        print(f"  {s:16s} {dt}  series not available"); continue
    good = abs(got - pub) < TOL
    ok &= good
    print(f"  {s:16s} {dt}  computed {got:6.3f}%  published {pub:4.1f}%  "
          f"diff {got-pub:+.3f}  {'OK' if good else 'MISMATCH'}")
print(f"\n  PIPELINE {'VALIDATED' if ok else 'BROKEN - stop here'}")

print("\n" + "=" * 88)
print("JOB 2  MEASURING THE REVISION, post-seam")
print("       source: MAS and MTI, Consumer Price Developments in January 2024, 23 Feb 2024,")
print("       and in December 2024, 23 Jan 2025: Table A.1 index levels, 2019 = 100")
print("=" * 88)
old = pd.read_csv("raw/cpi_2019base_all_items_releases.csv").set_index("date")["all_items_2019base"]

def yoy_old(dt):
    y, m = int(dt[:4]), int(dt[5:])
    return 100 * (old[dt] / old[f"{y-1}-{m:02d}"] - 1)

got = yoy("All Items", "2024-01")
pub = yoy_old("2024-01")
print(f"  All Items January 2024 year-on-year")
print(f"    as published at the time, 2019 base, HES 2017/18 weights   {pub:.3f}%  "
      f"(levels {old['2023-01']:.3f} -> {old['2024-01']:.3f}; printed as 2.9)")
print(f"    as it stands now,         2024 base, HES 2023 weights      {got:.3f}%")
print(f"    difference between the two vintages                        {got-pub:+.3f} pp")
print(f"\n  The same comparison for every month of 2024:")
gaps = []
for m in range(1, 13):
    dt = f"2024-{m:02d}"
    a, b = yoy("All Items", dt), yoy_old(dt)
    gaps.append(a - b)
    print(f"    {dt}   2024 base {a:6.3f}%   2019 base {b:6.3f}%   difference {a-b:+.3f} pp")
print(f"    range {min(gaps):+.3f} to {max(gaps):+.3f} pp; mean over the year {sum(gaps)/12:+.3f} pp")
print(f"\n  The difference comes from new weights and new samples of items and outlets")
print(f"  (SingStat ip-e61). It is not a measure of the GST effect and is not compared")
print(f"  with one. What it does mean: the December-to-January step in the current file")
print(f"  joins an old-basket December to a new-basket January, so no tax effect is read")
print(f"  from it. The old basket's own step for January 2024 is in 08_final_estimates.py.")

print("\n" + "=" * 88)
print("THE SEAM IS COMPOSITIONAL, NOT ONLY A REWEIGHTING")
print("=" * 88)
first = d.groupby("series")["date"].min()
new = sorted(first[first == "2024-01"].index)
print(f"  {len(new)} of {d.series.nunique()} series in this file begin exactly at 2024-01.")
print(f"  They did not exist in the old basket, so the January 2024 aggregate changes")
print(f"  composition as well as weights. Examples: {', '.join(new[:4])}.")
