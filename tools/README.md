# Analysis tools

The three scripts here are what the USB protocol was reconstructed with. They
are included so the findings in [`../docs/PROTOCOL.md`](../docs/PROTOCOL.md) can
be checked rather than taken on trust.

| Script | What it does |
|---|---|
| `exports.py` | parses the PE export table of `IUSB.dll` and prints each function's RVA |
| `disasm.py` | disassembles a range, annotating imports, exports and string references |
| `opcodes.py` | walks every export and extracts the `0x200000XX` command it issues |

## Supplying `IUSB.dll`

**No Leica file is distributed with this project.** Each script has a `PATH`
constant at the top pointing at a default install location:

```python
PATH = r"C:\Leica Geosystems\Sprinter_DataLoader\IUSB.dll"
```

Edit it to point at the copy from your own *Sprinter Configurer / Data Loader*
installation. If you do not have the Data Loader installed, these scripts have
nothing to read and you do not need them — the protocol description in
`docs/PROTOCOL.md` stands on its own.

## Requirements

`disasm.py` and `opcodes.py` need [Capstone](https://www.capstone-engine.org/):

```bash
pip install capstone
```

`exports.py` uses only the standard library.

## Examples

```bash
python exports.py                       # list exports and their addresses
python disasm.py                        # USBInit and USBEnd
python disasm.py 0x122d 0x54 transact   # a specific range: RVA, length, label
python opcodes.py                       # the command table
```

Addresses assume image base `0x10000000`, which is what the shipped DLL declares.
