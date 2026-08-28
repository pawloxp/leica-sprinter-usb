"""Wyciaga tablice rozkazow: dla kazdego eksportu IUSB.dll znajduje kod 0x2000xxxx
oraz dlugosci buforow przekazywane do transact() @0x1000122d."""
import struct, re, capstone

PATH = r"C:\Leica Geosystems\Sprinter_DataLoader\IUSB.dll"
b = open(PATH, "rb").read()
IMAGEBASE = 0x10000000
TRANSACT  = 0x1000122d
WRITEHLP  = 0x100011a0

pe    = struct.unpack_from("<I", b, 0x3C)[0]
nsec  = struct.unpack_from("<H", b, pe+6)[0]
optsz = struct.unpack_from("<H", b, pe+20)[0]
opt   = pe + 24
secs  = []
so = opt + optsz
for i in range(nsec):
    o = so + i*40
    name = b[o:o+8].rstrip(b"\0").decode("latin1")
    vsize, vaddr, rawsz, rawptr = struct.unpack_from("<IIII", b, o+8)
    secs.append((name, vaddr, vsize, rawptr, rawsz))

def rva2off(rva):
    for name, vaddr, vsize, rawptr, rawsz in secs:
        if vaddr <= rva < vaddr + max(vsize, rawsz):
            return rawptr + (rva - vaddr)
    return None

dd = opt + 96
exp_rva, _ = struct.unpack_from("<II", b, dd)
eo = rva2off(exp_rva)
nnames    = struct.unpack_from("<I", b, eo+24)[0]
addr_off  = rva2off(struct.unpack_from("<I", b, eo+28)[0])
names_off = rva2off(struct.unpack_from("<I", b, eo+32)[0])
ord_off   = rva2off(struct.unpack_from("<I", b, eo+36)[0])

funcs = []
for i in range(nnames):
    nrva = struct.unpack_from("<I", b, names_off + i*4)[0]
    noff = rva2off(nrva); end = b.index(b"\0", noff)
    nm = b[noff:end].decode("latin1")
    o_i = struct.unpack_from("<H", b, ord_off + i*2)[0]
    frva = struct.unpack_from("<I", b, addr_off + o_i*4)[0]
    funcs.append((frva, nm))
funcs.sort()

# granice funkcji = do nastepnego eksportu
TEXT_END = 0x1000 + 0x2fae
bounds = []
for i, (rva, nm) in enumerate(funcs):
    end = funcs[i+1][0] if i+1 < len(funcs) else TEXT_END
    bounds.append((rva, end, nm))

md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)

rows = []
for rva, end, nm in bounds:
    off = rva2off(rva)
    code = b[off:off + (end - rva)]
    opcode = None
    pushes = []
    calls_transact = False
    for ins in md.disasm(code, IMAGEBASE + rva):
        if ins.mnemonic == "mov" and "0x2000" in ins.op_str:
            m = re.search(r"(0x2[0-9a-f]{7})", ins.op_str)
            if m:
                opcode = int(m.group(1), 16)
        if ins.mnemonic == "push":
            t = ins.op_str.strip()
            if re.fullmatch(r"0x[0-9a-f]+", t):
                v = int(t, 16)
                if v < 0x1000:
                    pushes.append(v)
        if ins.mnemonic == "call":
            try:
                tgt = int(ins.op_str, 16)
            except ValueError:
                tgt = None
            if tgt == TRANSACT:
                calls_transact = True
    if opcode is not None or calls_transact:
        rows.append((nm, opcode, pushes[-4:], calls_transact))

print(f"{'Funkcja':26} {'Rozkaz':>12}  {'dlugosci (push)':22} transact")
print("-" * 76)
for nm, op, pu, ct in rows:
    ops = f"0x{op:08x}" if op is not None else "-"
    print(f"{nm:26} {ops:>12}  {str(pu):22} {'tak' if ct else ''}")

print(f"\nRazem funkcji uzywajacych transact/rozkazu: {len(rows)} ze 160")

known = [(nm, op) for nm, op, _, _ in rows if op is not None]
print(f"Z jawnym rozkazem: {len(known)}")
ops_only = sorted(set(op & 0xFFFF for _, op in known))
print("Zakres kodow (dolne 16 bitow):", f"0x{min(ops_only):04x} .. 0x{max(ops_only):04x}", f"({len(ops_only)} roznych)")
