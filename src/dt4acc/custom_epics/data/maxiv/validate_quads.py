import json

# ----------------------------------------------------------
# Load files
# ----------------------------------------------------------
with open("ao_R1_with_lattice_index.json") as f:
    ao = json.load(f)

with open("R1_lattice.json") as f:
    lattice = json.load(f)

# ----------------------------------------------------------
# Extract SQFI indexes
# ----------------------------------------------------------
# Path: SQFI.AT.ATParametersGroup.0.each.ElemIndex
sqfi_elem_index = (
    ao["SQFI"]["AT"]["ATParametersGroup"][0]["each"]["ElemIndex"]
)

# ----------------------------------------------------------
# Loop through indexes and check lattice elements
# ----------------------------------------------------------
for idx in sqfi_elem_index:
    try:
        elem = lattice[idx]
    except IndexError:
        print(f"Index {idx} is out of range for R1_lattice.json")
        continue

    fam = elem.get("FamName", None)

    if fam != "sqfi":
        print(
            f"⚠ Index {idx}: Expected FamName 'sqfi' but file has '{fam}'"
        )

print("Done checking SQFI lattice indexes.")
