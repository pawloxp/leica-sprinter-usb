"""Parsuje tablice eksportow IUSB.dll i lokalizuje kluczowe funkcje w pliku."""
import struct, sys

PATH = r"C:\Leica Geosystems\Sprinter_DataLoader\IUSB.dll"
b = open(PATH, "rb").read()

pe = struct.unpack_from("<I", b, 0x3C)[0]
assert b[pe:pe+4] == b"PE\0\0", "to nie PE"
machine = struct.unpack_from("<H", b, pe+4)[0]
nsec    = struct.unpack_from("<H", b, pe+6)[0]
optsz   = struct.unpack_from("<H", b, pe+20)[0]
opt     = pe + 24
magic   = struct.unpack_from("<H", b, opt)[0]
is64    = (magic == 0x20b)
print(f"machine=0x{machine:04x}  {'x64' if is64 else 'x86'}  sekcji={nsec}")
imagebase = struct.unpack_from("<Q" if is64 else "<I", b, opt + (24 if is64 else 28))[0]
print(f"ImageBase=0x{imagebase:x}")

# sekcje
secs = []
so = opt + optsz
for i in range(nsec):
    o = so + i*40
    name = b[o:o+8].rstrip(b"\0").decode("latin1")
    vsize, vaddr, rawsz, rawptr = struct.unpack_from("<IIII", b, o+8)
    secs.append((name, vaddr, vsize, rawptr, rawsz))
    print(f"  {name:8} RVA=0x{vaddr:06x} vsize=0x{vsize:05x} raw=0x{rawptr:06x} rawsz=0x{rawsz:05x}")

def rva2off(rva):
    for name, vaddr, vsize, rawptr, rawsz in secs:
        if vaddr <= rva < vaddr + max(vsize, rawsz):
            return rawptr + (rva - vaddr)
    return None

# katalog eksportow = data directory[0]
dd = opt + (112 if is64 else 96)
exp_rva, exp_size = struct.unpack_from("<II", b, dd)
print(f"\nExport dir RVA=0x{exp_rva:x} size=0x{exp_size:x}")
eo = rva2off(exp_rva)

(_, _, _, name_rva, ordbase, naddr, nnames,
 addr_rva, names_rva, ord_rva) = struct.unpack_from("<IIHHIIIII", b, eo)[:10] if False else (
    struct.unpack_from("<I", b, eo)[0],
    struct.unpack_from("<I", b, eo+4)[0],
    struct.unpack_from("<H", b, eo+8)[0],
    struct.unpack_from("<I", b, eo+12)[0],
    struct.unpack_from("<I", b, eo+16)[0],
    struct.unpack_from("<I", b, eo+20)[0],
    struct.unpack_from("<I", b, eo+24)[0],
    struct.unpack_from("<I", b, eo+28)[0],
    struct.unpack_from("<I", b, eo+32)[0],
    struct.unpack_from("<I", b, eo+36)[0],
)
print(f"funkcji={naddr} nazw={nnames} ordbase={ordbase}")

addr_off  = rva2off(addr_rva)
names_off = rva2off(names_rva)
ord_off   = rva2off(ord_rva)

INTERESTING = {"USBInit", "USBEnd", "USBDownLoad", "USBGetFile", "USBFileList",
               "USBGetFileSize", "USBGetSerialNo", "USBGet", "USBSet",
               "USBGetProductType", "USBGetMeasure", "USBGetUSBReturn"}

table = []
for i in range(nnames):
    nrva = struct.unpack_from("<I", b, names_off + i*4)[0]
    noff = rva2off(nrva)
    end = b.index(b"\0", noff)
    nm = b[noff:end].decode("latin1")
    o_i = struct.unpack_from("<H", b, ord_off + i*2)[0]
    frva = struct.unpack_from("<I", b, addr_off + o_i*4)[0]
    table.append((nm, frva, rva2off(frva)))

print(f"\n=== Kluczowe eksporty ({len(table)} razem) ===")
for nm, frva, foff in sorted(table, key=lambda t: t[1]):
    if nm in INTERESTING:
        print(f"  {nm:20} RVA=0x{frva:06x}  offset_w_pliku=0x{foff:06x}")

print("\n=== Pierwsze 12 eksportow wg adresu (poczatek .text) ===")
for nm, frva, foff in sorted(table, key=lambda t: t[1])[:12]:
    print(f"  {nm:22} RVA=0x{frva:06x} off=0x{foff:06x}")

# czy jest capstone
try:
    import capstone
    print("\ncapstone: DOSTEPNY", capstone.__version__)
except ImportError:
    print("\ncapstone: BRAK (mozna doinstalowac: py -m pip install capstone)")
