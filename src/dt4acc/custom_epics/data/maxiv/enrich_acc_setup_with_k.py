import json

acc_file = "accelerator_setup.json"
lat_file = "R1_lat.json"
out_file = "accelerator_setup_with_K.json"

# Load accelerator setup
with open(acc_file, "r") as f:
    accel = json.load(f)

# Load lattice
with open(lat_file, "r") as f:
    lat = json.load(f)

lat_elements = lat["elements"]

# Build lookup table: FamName → lattice element
lat_dict = {elem.get("FamName", ""): elem for elem in lat_elements}

# Process accelerator elements
for elem in accel:
    if elem.get("type") == "Quadrupole":
        name = elem.get("name", "")

        if name in lat_dict:
            lat_elem = lat_dict[name]

            poly = lat_elem.get("PolynomB", [])
            if len(poly) > 1:
                elem["k"] = poly[1]   # Copy PolynomB[1]
            else:
                elem["k"] = None
                print(f"Warning: PolynomB too short for {name}")

        else:
            print(f"Warning: No matching FamName found for {name}")

# Write updated accelerator_setup
with open(out_file, "w") as f:
    json.dump(accel, f, indent=2)

print("Done. Output written to", out_file)
