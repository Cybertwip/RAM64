"""Check both PDF pin tables, the Mega sketch and the generated KiCad netlist."""
from pathlib import Path
import csv
import os
import re
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent
SCHEMATIC = ROOT / "hardware/kicad"
CLI = os.environ.get("KICAD_CLI") or shutil.which("kicad-cli") or "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"
sketch = (ROOT / "hardware/firmware/RAM64/RAM64.ino").read_text()
pin_array = re.search(r"pins\[\]\s*=\s*\{([^}]+)\}", sketch).group(1)
with (SCHEMATIC / "pinout.csv").open() as f:
    rows = list(csv.DictReader(f))
assert len(rows) == 16
assert [s.strip() for s in pin_array.split(",")] == [row["pin"] for row in rows]
expected = {("J2", "1", "GND")}
for i, row in enumerate(rows):
    pin, r, c, node = f"A{i}", f"R{i+1}", f"C{i+1}", f"CELL{i:02}"
    assert list(row.values()) == [pin, f"D{54+i}", r, c, f"{4*i+3}..{4*i}", str(i//2),
                                  str(3*i+1), str(3*i+3)]
    expected.update({("J1", str(i+1), pin), (r, "1", pin), (r, "2", node),
                     (c, "1", node), (c, "2", "GND")})
with (SCHEMATIC / "connections.csv").open() as f:
    assert {(p["reference"], p["pin"], p["net"]) for p in csv.DictReader(f)} == expected

for language in ("wiring.pdf", "wiring-es.pdf"):
    table = subprocess.check_output(
        ["pdftotext", "-layout", "-f", "2", "-l", "2", ROOT / "docs" / language, "-"],
        text=True
    )
    for row in rows:
        pattern = r"\s+".join(re.escape(row[k]) for k in (
            "pin", "digital", "resistor", "capacitor", "row", "ground_row", "byte", "bits"))
        assert re.search(r"\b" + pattern + r"\b", table), (language, row)

with tempfile.TemporaryDirectory() as directory:
    xml = Path(directory) / "mega.xml"
    sheet = SCHEMATIC / "RAM64-Mega.kicad_sch"
    subprocess.run([CLI, "sch", "erc", "--exit-code-violations", "-o",
                    Path(directory) / "erc.txt", sheet], check=True)
    subprocess.run([CLI, "sch", "export", "netlist", "--format", "kicadxml",
                    "-o", xml, sheet], check=True)
    nets = ET.parse(xml).find("nets")
    actual = {(node.get("ref"), node.get("pin"), net.get("name").lstrip("/"))
              for net in nets for node in net}
    assert expected == actual, actual ^ expected
print("PASS · A0–A15, 81 terminals, both PDF guides and the Mega firmware")
