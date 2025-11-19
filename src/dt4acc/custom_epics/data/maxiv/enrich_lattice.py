import json

LATTICE_TO_AO = {
    "corrh": "HCM",
    "corrv": "VCM",
    "sqfo": "SQFO",
    "sqfi": "SQFI"
}

# ---------------------------------------------------
# Load files
# ---------------------------------------------------
with open("ao_R1.json") as f:
    ao = json.load(f)

with open("R1_lattice.json") as f:
    lattice = json.load(f)


# ---------------------------------------------------
# Build simple counters for each AO family
# We assume AO list order = lattice order for that family
# ---------------------------------------------------
ao_counters = {fam: 0 for fam in LATTICE_TO_AO.values()}

# Extract the device lists (already properly ordered)
ao_lists = {}
for fam in LATTICE_TO_AO.values():
    ao_lists[fam] = ao[fam]["DeviceName"]


# ---------------------------------------------------
# Process the lattice
# ---------------------------------------------------
new_lattice = []

for i, elem in enumerate(lattice):
    fam = elem.get("FamName", "")

    if fam not in LATTICE_TO_AO:
        # ignore
        new_lattice.append(elem)
        continue

    # AO family name
    ao_family = LATTICE_TO_AO[fam]

    # Which element number inside the family?
    k = ao_counters[ao_family]

    # Safety check: AO list not exhausted
    if k >= len(ao_lists[ao_family]):
        print(f"⚠ AO list exhausted for {ao_family}, index {k}")
        new_lattice.append(elem)
        continue

    new_name = ao_lists[ao_family][k]

    # Print only enriched ones
    print(f"{i:4d}: {fam}  →  {new_name}")

    # Modify element
    new_elem = elem.copy()
    new_elem["FamName"] = new_name

    new_lattice.append(new_elem)

    # Increment the AO counter for this magnet family
    ao_counters[ao_family] += 1


# ---------------------------------------------------
# Write result
# ---------------------------------------------------
with open("R1_lattice_enriched.json", "w") as f:
    json.dump(new_lattice, f, indent=4)

print("\nDone. Enriched file written to R1_lattice_enriched.json")
