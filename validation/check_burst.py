"""Check the actual ATmega2560 charge loop in a compiled RAM64.ino.elf."""
import argparse
import re
import subprocess

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("elf")
parser.add_argument("--objdump", default="avr-objdump")
args = parser.parse_args()
assembly = subprocess.check_output([args.objdump, "-d", "-z", args.elf], text=True)

# Keep zero words (NOPs). Measure edge to edge in the taken loop using
# ATmega2560 instruction times. After the last store the pin stays released.
instructions = {}
for line in assembly.splitlines():
    m = re.match(r"\s*([0-9a-f]+):\s+(?:[0-9a-f]{2}\s+)+(\w+)\s*(.*)", line)
    if m:
        instructions[int(m[1], 16)] = (m[2], m[3].split(";")[0].strip())

found = 0
for pc, (op, operands) in instructions.items():
    if op != "brne" or not operands.startswith(".-"):
        continue
    start = pc + 2 - int(operands[2:])
    loop = [instructions.get(i, ("", "")) for i in range(start, pc + 2, 2)]
    if not loop or loop[0][0] != "st" or sum(op == "st" for op, _ in loop) != 6:
        continue
    ticks = 0
    edges = []
    values = []
    assert loop[-2][0] == "dec"
    for opcode, operand in loop:
        if opcode == "st":
            assert operand.startswith("Z,")
            edges.append(ticks)
            values.append(operand.split(",")[1].strip())
        ticks += {"st": 2, "nop": 1, "dec": 1, "brne": 2}[opcode]
    assert values[0] != values[1] and values == values[:2] * 3
    assert loop[-2][1] not in values
    intervals = [end - begin for begin, end in zip(edges, edges[1:] + [ticks])]
    assert intervals == [11, 10, 11, 11, 10, 11], intervals
    assert 3 * 16_000_000 == 750_000 * ticks
    found += 1
assert found, "Missing 750 kHz burst in the compiled sketch"
print("PASS · 3 pull-up pulses per 64 clocks · 32 enabled, 32 released · nominal 750 kHz")
