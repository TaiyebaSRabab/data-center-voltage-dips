"""Run the supplied decks in ngspice and record comparable measurements."""
import argparse
import csv
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
MEASUREMENTS = (
    "rail_min_v", "cable_energy_j", "conduction_energy_j",
    "switching_proxy_energy_j", "output_esr_energy_j",
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ngspice", default="ngspice", help="path or name of ngspice executable")
    args = parser.parse_args()
    results = {}
    for deck in sorted((ROOT / "circuits").glob("*.cir")):
        output = subprocess.run([args.ngspice, "-b", str(deck)], text=True,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        if "analysis aborted" in output.stdout.lower():
            raise RuntimeError(f"{deck.name} aborted:\n{output.stdout}")
        measures = {}
        for name in MEASUREMENTS:
            row = re.search(rf"(?m)^\s*{name}\s*=\s*([+\-\d.eE]+)", output.stdout)
            if not row:
                raise RuntimeError(f"{deck.name} is missing {name}:\n{output.stdout}")
            measures[name] = float(row[1])
        results[deck.stem] = measures

    with (DATA / "spice_verification.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=("deck", *MEASUREMENTS))
        writer.writeheader()
        for name, values in results.items():
            writer.writerow({"deck": name, **values})

    summary_path = DATA / "summary.json"
    summary = json.loads(summary_path.read_text())
    summary["spice_verification"] = {
        name: {f"{mode}_min_V": results[f"{case}_{mode}"]["rail_min_v"]
               for mode in ("switching", "averaged")}
        for name, case in (("nominal", "production_12V"), ("derated", "worst_corner"))
    }
    summary_path.write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary["spice_verification"], indent=2))


if __name__ == "__main__":
    main()
