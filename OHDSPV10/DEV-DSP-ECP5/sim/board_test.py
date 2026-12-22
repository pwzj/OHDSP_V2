"""Pin-to-pin test of the ULX3S design: loads routes over the serial pins and checks audio at the header.
Run: python board_test.py   (needs iverilog and vvp)"""
import os, random, struct, subprocess, sys, tempfile, zlib
HDL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "hdl")
FILES = [os.path.join(HDL, "..", "sim", "board_tb.sv"), os.path.join(HDL, "boards", "ulx3s.sv")] + \
        [os.path.join(HDL, f) for f in ("audio_ports.sv", "dsp_system.sv", "control.sv", "dsp_core.sv", "tile.sv", "mul36.sv")]
FRAMES = 60

def frame(t, pl=b""):
    b = struct.pack("<BBHH", 1, t, 7, len(pl)) + pl
    return b"OD" + b + struct.pack("<I", zlib.crc32(b))

def main():
    fails = 0
    def check(name, ok, detail=""):
        nonlocal fails; fails += not ok; print("ok  " if ok else "FAIL", name, detail)
    random.seed(4); d = tempfile.mkdtemp()
    x = [[random.choice([0x7FFFFF, 0x800000, 0, 1, 0xFFFFFF]) if n % 9 == 0 else random.getrandbits(24) for _ in range(8)] for n in range(FRAMES)]
    open(os.path.join(d, "board_x.hex"), "w").write("\n".join("%06x" % v for f in x for v in f))
    # Routes each input straight to the output with the same number
    routes = b"".join((0x400 + 31 * 32 + i).to_bytes(5, "little") for i in range(8))
    halt = (14 << 31).to_bytes(5, "little")
    send = frame(1) + frame(0x10, struct.pack("<BBH", 0, 4, 504) + routes) + \
           frame(0x10, struct.pack("<BBH", 0, 0, 0) + halt) + frame(0x20, b"\1")
    assert len(frame(1)) == 12 and len(send) == 12 + 56 + 21 + 13
    open(os.path.join(d, "board_ser.hex"), "w").write("\n".join("%02x" % c for c in send))
    subprocess.run(["iverilog", "-g2012", "-o", os.path.join(d, "b.vvp")] + FILES, check=True)
    subprocess.run(["vvp", "-n", "b.vvp"], cwd=d, check=True, stdout=subprocess.DEVNULL, timeout=100)
    ser = b""; outs = []; noise = None; left = None
    for line in open(os.path.join(d, "board_out.txt")):
        w = line.split()
        if w[0] == "s": ser += bytes([int(w[1], 16)])
        elif w[0] == "d":
            v = [int(q, 16) for q in w[2:]] if "x" not in line and "z" not in line else [None] * 4
            if w[1] == "0": left = v
            elif left: outs.append([q for pair in zip(left, v) for q in pair])
        elif w[0] == "p": period, mclks = float(w[1]), int(w[2])
        elif w[0] == "l": leds = w[1]
        elif w[0] == "m": mean = int(w[1]) / int(w[2])
        elif w[0] == "n": noise = len(outs)
    check("identify over the USB serial pins", ser[:21] == frame(0x81, b"\0TDSP\1\1\x0b\x08")[:21], ser[:21].hex())
    rate = 1e12 / period
    check("sample rate", abs(rate - 48014) < 5, f"{rate:.0f} Hz"); check("MCLK is 256 x", mclks == 256)
    # Find each run of outputs in the repeating input sequence; the offset must be the same for all eight channels
    good = 0; start = next((i for i, o in enumerate(outs) if any(o)), 0)
    offs = [k for k in range(FRAMES) if all(outs[start + 5 + j] == x[(k + j) % FRAMES] for j in range(FRAMES))]
    check("all 8 inputs reach all 8 outputs bit for bit", len(offs) == 1, f"{FRAMES * 8} samples")
    check("lights: running, no fault, signal", leds[6] == "1" and leds[5] == "0" and leds[:4] == "1111", leds)
    check("headphone jack level", abs(mean - 9.75) < 0.01, f"{mean:.4f}, 9.75 wanted")
    tail = outs[noise + 2:]
    check("noise switch", len({o[0] for o in tail}) == len(tail) > 5 and all(o[0] == o[1] for o in tail))
    sys.exit(fails > 0)
main()
