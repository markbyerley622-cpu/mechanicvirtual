"""Section 7: can a buyer distinguish enforced from unenforced vesting?

The app surfaces an `isLocked` boolean per bucket. If that flag reliably tracks
real on-chain enforcement, buyers CAN tell and a 'verified vesting' product has
no wedge. If it diverges, they cannot.
"""
import csv, json, os
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data", "virtuals")
OUT = os.path.join(ROOT, "analysis")

V = list(csv.DictReader(open(os.path.join(DATA, "vesting.csv"), newline="", encoding="utf-8")))

# de-duplicate to one row per (project, bucket)
seen, buckets = set(), []
for v in V:
    k = (v["virtual_id"], v["bucket"], v["amount_tokens"])
    if k in seen:
        continue
    seen.add(k)
    buckets.append(v)

matrix = Counter()
divergent = []
for b in buckets:
    flag = b["is_locked_flag"] == "True"
    real = b["enforced_onchain"] == "True"
    matrix[(flag, real)] += 1
    if flag != real:
        divergent.append({
            "project": b["project"], "symbol": b["symbol"], "app_url": b["app_url"],
            "bucket": b["bucket"], "amount_tokens": b["amount_tokens"],
            "pct_of_supply": b["pct_of_supply"],
            "app_says_locked": flag, "actually_enforced": real,
        })

tot = sum(matrix.values())
agree = matrix[(True, True)] + matrix[(False, False)]
res = {
    "buckets_examined": tot,
    "matrix": {
        "app_locked_AND_enforced": matrix[(True, True)],
        "app_locked_BUT_not_enforced": matrix[(True, False)],
        "app_unlocked_BUT_enforced": matrix[(False, True)],
        "app_unlocked_AND_not_enforced": matrix[(False, False)],
    },
    "agreement_pct": round(agree / tot * 100, 2) if tot else None,
    "divergent_buckets": len(divergent),
    "divergent_examples": divergent[:20],
    "interpretation": None,
}
if matrix[(True, False)] == 0 and matrix[(False, True)] == 0:
    res["interpretation"] = (
        "isLocked tracks real enforcement perfectly in this sample. A buyer who reads the "
        "flag CAN distinguish enforced from unenforced vesting -> a standalone 'verified "
        "vesting' oracle has little wedge. The gap is PRESENTATION (the flag is a raw API "
        "field and the page still prints the promised cliff in prose), not DATA.")
else:
    res["interpretation"] = (
        "isLocked diverges from real enforcement -> buyers relying on the app are misled and "
        "an independent verifier has a genuine wedge.")

print(json.dumps(res, indent=2)[:3000])
json.dump(res, open(os.path.join(OUT, "visibility.json"), "w", encoding="utf-8"), indent=2)
print("\nwrote analysis/visibility.json")
