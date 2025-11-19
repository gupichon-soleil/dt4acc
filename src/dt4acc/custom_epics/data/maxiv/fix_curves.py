import json
from pathlib import Path

INPUT = Path("accelerator_setup.json")
OUTPUT = Path("accelerator_setup_fixed.json")


def normalize_curve(curve):
    """
    Accepts curve in formats:
    - None
    - []
    - [[list_of_indep_values, list_of_dep_values]]
    - {"curve": [...]}

    Returns proper:
    {"curve": [ {"indep": x, "dep": y}, ... ]}
    or None
    """

    if curve is None:
        return None

    # Already correct
    if isinstance(curve, dict) and "curve" in curve:
        return curve

    # Format: [ [ indep_list , dep_list ] ]
    if isinstance(curve, list):
        if len(curve) == 0:
            return None

        inner = curve[0]

        if (
            isinstance(inner, list) and len(inner) == 2
            and isinstance(inner[0], list)
            and isinstance(inner[1], list)
        ):
            indep_list = inner[0]
            dep_list = inner[1]

            if len(indep_list) != len(dep_list):
                raise ValueError("Curve indep/dep lists differ in length")

            points = [
                {"indep": float(x), "dep": float(y)}
                for x, y in zip(indep_list, dep_list)
            ]

            return {"curve": points}

    # Unknown → keep None
    return None


def fix_file(data):
    fixed = []

    for entry in data:
        new_entry = dict(entry)

        new_entry["forward_curve"] = normalize_curve(entry.get("forward_curve"))
        new_entry["backward_curve"] = normalize_curve(entry.get("backward_curve"))

        fixed.append(new_entry)

    return fixed


def main():
    print(f"Loading {INPUT} ...")
    with INPUT.open() as f:
        data = json.load(f)

    print("Fixing curves ...")
    fixed_data = fix_file(data)

    print(f"Writing {OUTPUT} ...")
    with OUTPUT.open("w") as f:
        json.dump(fixed_data, f, indent=2)

    print("DONE. Output written to accelerator_setup_fixed.json")


if __name__ == "__main__":
    main()
