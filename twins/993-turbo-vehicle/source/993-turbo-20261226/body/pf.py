"""Rebuild the private 993 catalogue indices from read-only local evidence."""
import csv
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
PF = Path.home() / "projects/porschefanatics.com/data"
RS, US = "pet-993-pdf-rsworkshop", "pet-classic-993"


def read(name):
    return json.loads((PF / (name + ".json")).read_bytes())


def export(name, columns, rows):
    path = HERE / name
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(columns.split())
        writer.writerows(rows)
    with path.open(newline="", encoding="utf-8") as f:
        records = list(csv.DictReader(f))
    assert len(records) == len(rows) and all(None not in row and None not in row.values() for row in records)
    print(name, len(rows), hashlib.sha256(path.read_bytes()).hexdigest())


if __name__ == "__main__":
    assert __debug__
    pet = json.loads((HERE / "pdf/verified-data.json").read_bytes())
    assert pet["sources"]["PET"]["sha256"] == "b67cf3586f9a92bee5ccc8e84462515231c84ddd23c610e4a2e739fedb1166aa"
    cars = {v["id"] for v in read("vehicles")["vehicles"] if v["generationId"] == "993"}
    assert len(cars) == 8 and "993-turbo" in cars
    source = read("oem-parts")
    assert {v["id"] for v in source["petSources"] if v["generationId"] == "993"} == {RS, US}
    listed = [v for v in read("oem-listed")["listings"] if v["generationId"] == "993"]
    curated = [v for v in source["oemParts"] if v["generationId"] == "993"]
    assert Counter(r["petSourceId"] for r in listed) == {RS: 6240, US: 6624}
    assert len(curated) == 15 and all(r["depth"] == "read" and r["petSourceId"] == RS for r in curated)
    queue = read("oem-sourcing-queue-993")
    status = {r["oemReference"]: r["status"] for r in queue["entries"]}
    assert queue["generationId"] == "993" and queue["summary"]["catalogueRows"] == len(listed) + len(curated)
    assert queue["summary"]["distinctReferences"] == len(status) == 6013
    assert set(status) == {r["oemReference"] for r in listed + curated}
    complete = {r["oemReference"] for r in read("oem-sourcing-993")["entries"]}
    assert complete == {n for n, state in status.items() if state == "complete"}
    rows, index = [], {}
    for r in listed + curated:
        n, fig, src = r["oemReference"], r["petIllustration"], r["petSourceId"]
        curated_row = r["depth"] == "read"
        pos = r["petPosition"] if curated_row else r["position"]
        page = r["petIllustrationPage"] if curated_row else r["petPage"]
        key = (n, fig, str(pos), src)
        assert key not in index
        index[key] = (page, r.get("revision") or "")
        rows.append(["993", src, r["depth"], n, r.get("revision"), fig, pos, page,
                     "illustration" if curated_row else "listing", "|".join(r.get("fitsVehicles", [])), status[n]])
    for pattern, counts in [(r"8\d\d-", (4560, 2130, 85, 7)), (r"80[1-5]-", (1923, 898, 37, 7))]:
        group = [r for r in rows if re.match(pattern, r[5])]
        assert (len(group), len({r[3] for r in group}), len({r[5] for r in group}),
                sum(r[2] == "read" for r in group)) == counts

    matches = []
    for p in pet["catalogue"]:
        key = (p["number"], p["figure"], str(p["item"]))
        rs = index[(*key, RS)]
        us = index.get((*key, US), ("", ""))
        matches.append([*key, p["page"], p["label"], p["applicability"], *rs, *us, status[key[0]]])
    assert len(matches) == len({r[0] for r in matches}) == 12
    assert sum(bool(r[8]) for r in matches) == 7
    assert Counter(r[-1] for r in matches) == {"complete": 1, "genuine-candidate-only": 3, "unmatched": 8}
    lit = {(r["partNumber"], r["group"], r["page"]) for r in read("factory-literature")["entries"]}
    assert ("WKD 993 030 96", "021-24", 128) in lit
    assert all(("WKD 483 " + code, "011-05", 13) in lit for code in ("220", "221", "230"))
    m = [r for r in read("forum-measurements")["measurements"] if "993" in r["generationIds"]]
    assert len(m) == 78 and sum("993 Turbo" in r.get("models", []) for r in m) == 4
    assert sum(any(v.get("generationId") == "993" for v in r["fitment"]) for r in read("community-files")["files"]) == 4

    export("pf.csv", "number figure position pdf_en_page item applicability rs_page rs_revision us_page us_revision sourcing", matches)
    export("pf-all.csv", "generation_id pet_source_id depth number revision figure position page page_kind fits_vehicle_ids sourcing", rows)
