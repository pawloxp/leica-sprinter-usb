"""Deasembler IUSB.dll z adnotacjami: nazwy eksportow, importy, stringi."""
import struct, sys, capstone

PATH = r"C:\Leica Geosystems\Sprinter_DataLoader\IUSB.dll"
b = open(PATH, "rb").read()
IMAGEBASE = 0x10000000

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

# --- eksporty ---
dd = opt + 96
exp_rva, _ = struct.unpack_from("<II", b, dd)
eo = rva2off(exp_rva)
naddr, nnames = struct.unpack_from("<II", b, eo+20)[0], struct.unpack_from("<I", b, eo+24)[0]
addr_off  = rva2off(struct.unpack_from("<I", b, eo+28)[0])
names_off = rva2off(struct.unpack_from("<I", b, eo+32)[0])
ord_off   = rva2off(struct.unpack_from("<I", b, eo+36)[0])
EXPORTS = {}
for i in range(nnames):
    nrva = struct.unpack_from("<I", b, names_off + i*4)[0]
    noff = rva2off(nrva); end = b.index(b"\0", noff)
    nm = b[noff:end].decode("latin1")
    o_i = struct.unpack_from("<H", b, ord_off + i*2)[0]
    frva = struct.unpack_from("<I", b, addr_off + o_i*4)[0]
    EXPORTS[IMAGEBASE + frva] = nm

# --- importy (IAT) ---
imp_rva, _ = struct.unpack_from("<II", b, dd + 8)
IMPORTS = {}
if imp_rva:
    io = rva2off(imp_rva)
    k = 0
    while True:
        oft, tds, fwd, namerva, fthunk = struct.unpack_from("<IIIII", b, io + k*20)
        if namerva == 0: break
        no = rva2off(namerva); dllname = b[no:b.index(b"\0", no)].decode("latin1")
        t_rva = oft or fthunk
        to = rva2off(t_rva); j = 0
        while True:
            ent = struct.unpack_from("<I", b, to + j*4)[0]
            if ent == 0: break
            if not (ent & 0x80000000):
                hn = rva2off(ent + 2)
                fn = b[hn:b.index(b"\0", hn)].decode("latin1")
                IMPORTS[IMAGEBASE + fthunk + j*4] = f"{dllname}!{fn}"
            j += 1
        k += 1

def as_string(va):
    rva = va - IMAGEBASE
    off = rva2off(rva)
    if off is None: return None
    end = off
    while end < len(b) and end - off < 60 and 0x20 <= b[end] <= 0x7E:
        end += 1
    if end < len(b) and b[end] == 0 and end - off >= 3:
        return b[off:end].decode("latin1")
    return None

def annotate(va):
    bits = []
    if va in EXPORTS: bits.append(f"<{EXPORTS[va]}>")
    if va in IMPORTS: bits.append(f"[{IMPORTS[va]}]")
    s = as_string(va)
    if s: bits.append(f'"{s}"')
    return "   ; " + "  ".join(bits) if bits else ""

md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
md.detail = False

def disasm(rva, length, title=""):
    off = rva2off(rva)
    code = b[off:off+length]
    print(f"\n===== {title or hex(rva)}  (RVA 0x{rva:x}, {length} B) =====")
    for ins in md.disasm(code, IMAGEBASE + rva):
        line = f"  {ins.address:08x}  {ins.mnemonic:7} {ins.op_str}"
        note = ""
        for tok in ins.op_str.replace(",", " ").replace("[", " ").replace("]", " ").split():
            if tok.startswith("0x"):
                try: v = int(tok, 16)
                except ValueError: continue
                if v > 0x10000000:
                    note += annotate(v)
        print(line + note)

if __name__ == "__main__":
    targets = [(0x12cf, 0x130c - 0x12cf, "USBInit"),
               (0x130c, 0x133f - 0x130c, "USBEnd")]
    if len(sys.argv) > 1:
        rva = int(sys.argv[1], 16); ln = int(sys.argv[2], 16) if len(sys.argv) > 2 else 0x100
        targets = [(rva, ln, sys.argv[3] if len(sys.argv) > 3 else "")]
    for rva, ln, t in targets:
        disasm(rva, ln, t)
