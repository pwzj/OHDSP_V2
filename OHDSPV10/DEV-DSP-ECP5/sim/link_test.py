"""Host-link protocol test against the simulated board. Run: python link_test.py   (needs iverilog and vvp)"""
import os, struct, subprocess, sys, tempfile, zlib
HDL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "hdl")
FILES = [os.path.join(HDL, f) for f in ("dsp_system.sv", "control.sv", "dsp_core.sv", "tile.sv", "mul36.sv")]

def main():
    d = tempfile.mkdtemp(); vvp = os.path.join(d, "sys.vvp")
    subprocess.run(["iverilog", "-g2012", "-o", vvp, os.path.join(HDL, "..", "sim", "system_tb.sv")] + FILES, check=True, stderr=subprocess.DEVNULL)
    p = subprocess.Popen(["vvp", "-n", vvp], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    assert p.stdout.readline().strip() == "ready"
    def raw(data):
        p.stdin.write("1 %x " % len(data) + " ".join("%x" % c for c in data) + "\n"); p.stdin.flush()
        return bytes(int(x, 16) for x in p.stdout.readline().split()[2:])
    def frame(t, pl=b"", seq=1, bad=0, ver=1):
        b = struct.pack("<BBHH", ver, t, seq, len(pl)) + pl
        return b"OD" + b + struct.pack("<I", zlib.crc32(b) ^ bad)
    def tx(t, pl=b"", seq=1, **k):
        r = raw(frame(t, pl, seq, **k))
        if not r: return None
        assert r[:2] == b"OD" and r[3] == t | 0x80 and r[4:6] == struct.pack("<H", seq), r
        assert zlib.crc32(r[2:-4]) == struct.unpack("<I", r[-4:])[0] and len(r) == 12 + struct.unpack("<H", r[6:8])[0]
        return r[8:-4]
    fails = 0
    def check(name, got, want):
        nonlocal fails; ok = got == want; fails += not ok
        print("ok  " if ok else "FAIL", name, "" if ok else (got, want))
    wr = lambda t, sp, ad, n=1: struct.pack("<BBH", t, sp, ad) + b"\1\2\3\4\5" * n
    check("identify", tx(1, seq=0x1234), b"\0TDSP\1\2\x0a\x08")
    check("bad checksum is ignored", tx(2, bad=1), None)
    check("wrong version is ignored", tx(2, ver=9), None)
    check("recovers after noise", raw(b"\x55OOD" [0:3] + frame(1))[8:9], b"\0")
    check("counts checksum errors", tx(2)[10:12], b"\1\0")
    check("unknown type", tx(0x77), b"\1")
    check("write 200 words", tx(0x10, wr(1, 1, 20, 200)), b"\0")
    check("part word", tx(0x10, wr(1, 1, 20) + b"\1"), b"\2")
    check("no such tile", tx(0x10, wr(2, 1, 20)), b"\3")
    check("no such space", tx(0x10, wr(0, 5, 0)), b"\3")
    check("run", tx(0x20, b"\1"), b"\0")
    check("data write refused while running", tx(0x10, wr(1, 1, 20)), b"\4")
    check("live coefficient bank refused", tx(0x10, wr(1, 2, 20)), b"\4")
    check("spare coefficient bank accepted", tx(0x10, wr(1, 2, 1044)), b"\0")
    check("switch bank", tx(0x21, b"\1"), b"\0")
    check("old bank is now spare", tx(0x10, wr(1, 2, 20)), b"\0")
    check("tag", tx(0x22, b"abcd"), b"\0")
    s = tx(2); check("status", (s[1], s[12:16]), (3, b"abcd"))
    check("meters", tx(0x30, struct.pack("<HH", 510, 2)), b"\0" * 11)
    check("too many meters", tx(0x30, struct.pack("<HH", 0, 201)), b"\3")
    check("stop", tx(0x20, b"\0"), b"\0"); check("stopped", tx(2)[1] & 1, 0)
    p.stdin.write("0\n"); p.stdin.close(); p.wait(); sys.exit(fails > 0)
main()
