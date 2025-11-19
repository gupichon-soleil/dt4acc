import json

input_file = "R1_lattice_json_from_pyat.json"
output_file = "R1_lat.json"

# Load lattice
with open(input_file, "r") as f:
    lat = json.load(f)

elements = lat["elements"]

# Process each element using its index
for idx, elem in enumerate(elements):
    fam = elem.get("FamName", "")
    idx2 = idx + 2  # start indexing at 2

    # Rename rules
    if fam == "corrh":
        elem["FamName"] = f"hcm{idx2}"
    elif fam == "corrv":
        elem["FamName"] = f"vcm{idx2}"
    else:
    # For all other FamNames append index
        elem["FamName"] = f"{fam}{idx2}"
    # corrh_ac and corrv_ac remain unchanged unless you want otherwise
    # If they should also be renamed, tell me and I will update the script.

# Write modified lattice
with open(output_file, "w") as f:
    json.dump(lat, f, indent=2)

print("Done. Output written to", output_file)
