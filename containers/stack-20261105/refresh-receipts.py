"""Summarize local build receipts without copying logs or host-specific paths."""
import argparse
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re


def valid_timestamp(value):
    stamp = "%Y-%m-%dT%H:%M:%SZ"  # build-one.sh writes UTC to the second.
    try:
        return datetime.strptime(value, stamp).strftime(stamp) == value
    except ValueError:
        return False


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("receipts", type=Path)
args = parser.parse_args()
root = Path(__file__).resolve().parent
results = []
for recipe in sorted(root.glob("*.Dockerfile")):
    digest = hashlib.sha256(recipe.read_bytes()).hexdigest()
    attempts = []
    for directory in args.receipts.glob(recipe.stem + ".*"):
        if not (directory / "build-exit-code.txt").exists() and not (directory / "started.txt").exists():
            continue
        item = {"receipt": directory.name}
        for key, name in (("build_exit", "build-exit-code.txt"),
                          ("smoke_exit", "smoke-exit-code.txt")):
            path = directory / name
            item[key] = int(path.read_text()) if path.exists() else None
        for key, name in (("image", "image.txt"), ("image_id", "image-id.txt"),
                          ("recipe_sha256", "recipe.sha256"),
                          ("started", "started.txt"), ("finished", "finished.txt")):
            path = directory / name
            if path.exists():
                item[key] = path.read_text().strip()
        attempts.append(item)
    attempts.sort(key=lambda item: (item.get("started", ""), item["receipt"]))
    # Only a known different recipe can be excluded from the ordering.
    matching = [item for item in attempts
                if not re.match(r"[0-9a-f]{64}(?:\s|$)", item.get("recipe_sha256", ""))
                or item["recipe_sha256"].split()[0] == digest]
    # An undated attempt could be newer than a previous success.
    ordered = all(valid_timestamp(item.get("started", "")) for item in matching)
    # Receipts have random suffixes, so name order cannot settle a tie.
    tied = len(matching) > 1 and matching[-1].get("started") == matching[-2].get("started")
    latest = matching[-1] if matching and ordered and not tied else None
    passed = bool(latest and latest.get("recipe_sha256", "").split()[:1] == [digest]
                  and latest["build_exit"] == 0 and latest["smoke_exit"] == 0
                  and valid_timestamp(latest.get("finished", ""))
                  and latest["finished"] >= latest["started"]
                  and re.fullmatch(r"sha256:[0-9a-f]{64} linux/amd64 [1-9][0-9]*", latest.get("image", ""))
                  and latest.get("image_id") == latest["image"].split()[0])
    results.append({"name": recipe.stem,
                    "recipe": "containers/stack-20261105/" + recipe.name,
                    "current_recipe_sha256": digest,
                    "attempts": attempts, "passed": passed,
                    "current_receipt": latest["receipt"] if latest else None})
if not any(result["attempts"] for result in results):
    parser.error("no build receipts found for these recipes; existing summaries unchanged")
results_path = root / "build-results.json"
if results_path.exists():
    previous = json.loads(results_path.read_text())["images"]
    supplied = {item["receipt"]: item for row in results for item in row["attempts"]}
    for row in previous:
        for old in row["attempts"]:
            # A running build can add fields, but cannot lose or change recorded evidence.
            current = supplied.get(old["receipt"])
            if current is None or any(current.get(k) != v for k, v in old.items() if v not in (None, "")):
                parser.error("incomplete or changed receipt history; existing summaries unchanged")
inventory_path = root / "inventory.json"
inventory = json.loads(inventory_path.read_text())
by_name = {item["name"]: item for item in results}
for row in inventory["recipes"]:
    original = Path(row["original_recipe"])
    name = original.parent.name if original.name == "Dockerfile" else original.stem
    candidate = row.get("candidate_recipe")
    result = by_name.get(Path(candidate).stem if candidate else name)
    if result:
        row["candidate_recipe"] = result["recipe"]
        row["status"] = "built_cpu_smoke_passed" if result["passed"] else "prepared_not_passed"
        row["build_receipt"] = result["current_receipt"]
results_path.write_text(json.dumps({
    "scope": "Linux amd64 CPU checks only; no GPU acceptance",
    "images": results}, indent=2) + "\n")
inventory_path.write_text(json.dumps(inventory, indent=2) + "\n")
print(json.dumps({"passing_current_recipes": sum(item["passed"] for item in results),
                  "prepared": len(results), "inventory": inventory["recipe_count"]}))
