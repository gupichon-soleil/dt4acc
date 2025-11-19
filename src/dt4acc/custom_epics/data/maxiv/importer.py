import json
import hashlib

INPUT_FILE = "ao_R1_dt4acc.json"
OUTPUT_FILE = "accelerator_setup.json"


# Generate deterministic MongoDB-like ObjectId per entry
def make_object_id(entry):
    # Unique hash based on name + pc
    base = (entry.get("name", "") + entry.get("pc", "")).encode("utf-8")
    return {"$oid": hashlib.md5(base).hexdigest()[:24]}


if __name__ == "__main__":

    with open(INPUT_FILE, "r") as f:
        data = json.load(f)

    updated = []
    for entry in data:
        if "_id" not in entry:
            entry["_id"] = make_object_id(entry)
        updated.append(entry)

    with open(OUTPUT_FILE, "w") as f:
        json.dump(updated, f, indent=2)

    print(f"Updated {len(updated)} elements. Saved as {OUTPUT_FILE}")
