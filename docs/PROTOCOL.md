# Leica Sprinter — USB protocol

Reconstructed 2026-08-28 by disassembling Leica's user-mode `IUSB.dll` (x86,
~12 KB of code) that ships with *Sprinter Configurer / Data Loader 1.46*, and
verified against a **Sprinter 250M, firmware P08.07.05**.

No Leica code or binaries are reproduced here — this is an independent
description of observable device behaviour, written so that owners of the
hardware can read their own measurements on current operating systems.

Everything below marked **verified** was executed against a real instrument.
Anything marked *inferred* was read out of the disassembly but not exercised.

---

## 1. Why this document exists

The official Data Loader talks to the instrument through `usbsamp.sys`, a Leica
build of the Microsoft WDK `usbsamp` sample. That driver is cross-signed with a
certificate issued in 2010. On a Windows 10/11 installation that was clean-installed
with Secure Boot enabled, the kernel refuses to load it:

```
Kernel-PnP  219   The driver \Driver\usbsampamd64 failed to load.  Status: 0xC000026C
CodeIntegrity 3077  ... did not meet the Authenticode signing level requirements
Device Manager      Code 39 (CM_PROB_DRIVER_FAILED_LOAD)
```

There is no newer signed driver and no newer Data Loader. Binding the device to
Microsoft's inbox **WinUSB** driver makes it reachable again, but the official
application cannot use it (see §3), so the protocol has to be spoken directly.

---

## 2. USB descriptors — **verified**

```
idVendor  0x0919   idProduct 0x0100   bcdDevice 0x0100
iManufacturer  "Leica Geosystems Technolog"
iProduct       "Sprinter"
Configuration 1, bMaxPower 400 mA
  Interface 0, class 255 / sub 255 / proto 255   (vendor specific)
    ep 0x01  OUT  INTERRUPT  wMaxPacketSize 16   bInterval 10
    ep 0x02  OUT  BULK       wMaxPacketSize 64
    ep 0x83  IN   BULK       wMaxPacketSize 64
```

The instrument is powered from USB. Its socket sits inside the battery
compartment and the battery holder has to be removed to reach it, so the device
cannot run on batteries while the cable is attached.

---

## 3. Transport — **verified**

`USBInit` in `IUSB.dll` does nothing but open two named pipes and hand back a
status. **There is no handshake, no wake-up packet and no initialisation
sequence.**

```c
USBInit():
    hWrite = CreateFileA("<device interface path>\\PIPE01")
    if (hWrite == INVALID) return 3
    hRead  = CreateFileA("<device interface path>\\PIPE02")
    if (hRead  == INVALID) { CloseHandle(hWrite); return 3 }
    return 0
```

`PIPE01` / `PIPE02` are the child file objects that the WDK `usbsamp` driver
creates per endpoint. Pipes are numbered from zero in descriptor order, so:

| IUSB.dll pipe | endpoint | direction |
|---|---|---|
| `PIPE00` (unused) | `0x01` | interrupt OUT |
| `PIPE01` | `0x02` | **bulk OUT — commands** |
| `PIPE02` | `0x83` | **bulk IN — responses** |

This is also *why the official Data Loader cannot work over WinUSB*: WinUSB
exposes no such `\PIPEnn` paths, so `CreateFileA` fails and `USBInit` returns 3.

### Timing is part of the protocol

The two transfer helpers sleep before every transfer. These delays are **not
optional** — without them the instrument simply never answers, which looks
exactly like a dead device:

```c
write_pipe(buf, len):  Sleep(200 ms); WriteFile(hWrite, buf, len)
read_pipe(buf, len):   Sleep( 75 ms); ReadFile (hRead,  buf, len)

transact(cmd, cmdLen, resp, respLen):
    Sleep(75 ms)
    if (!write_pipe(cmd, cmdLen)) return failure
    read_pipe(resp, respLen)
    Sleep(75 ms)
    return (bytesRead == respLen)
```

Requests and replies are **fixed length**. There is no framing, no length
prefix at the transport layer, no terminator and no checksum.

### The first transaction is swallowed — **verified**

Immediately after the pipes are opened, the instrument accepts one command and
never answers it. The write succeeds; the read times out. Every transaction
after that behaves normally.

This is easy to misread as a dead instrument, because the symptom is identical
to a device that is switched off. Send one throwaway command on connect and
discard the result — `Sprinter._prime()` in `sprinter_usb.py` does exactly that.

Nothing in `IUSB.dll` compensates for this, so the original Data Loader probably
loses its first query too and simply never shows it.

---

## 4. Simple commands — **verified**

A simple command is four bytes, little-endian:

```
0x200000XX        XX = command number
```

Replies are one of two shapes:

* **text** — `uint16` length (LE) followed by that many ASCII bytes
* **scalar** — 4 bytes, either `int32` or IEEE-754 `float32`, both LE

Observed on a Sprinter 250M:

```
0x31 -> 07 00 "2xxxxxx"        serial number (redacted)
0x2f -> 0b 00 "Sprinter250"    product name
0x30 -> 07 00 "Variant"        product type
0x2a -> 09 00 "P08.07.05"      firmware version
0x0d -> 00 00 e4 41            temperature, float32 = 28.5 °C
0x3b -> 01 00 00 00            data recording = on
0x44 -> 02 00 00 00            PCBA version
```

### Command numbers

Extracted from the export table of `IUSB.dll`; 73 distinct numbers in the range
`0x02`–`0x4d`. The reader is `opcodes.py` in this repository.

| # | Function | # | Function |
|---|---|---|---|
| `0x02` | GetImage | `0x2a` | GetSoftwareVer |
| `0x03` | GetRowImage | `0x2c` | GetCaptureMode |
| `0x04` | GetColImage | `0x2d` | GetExposureMode |
| `0x05` | GetExpTime | `0x2f` | GetProductName |
| `0x06` | GetOpticScale | `0x30` | GetProductType |
| `0x07` | GetOpticOffset | `0x31` | GetSerialNo |
| `0x08` | GetPixOffset | `0x35` | GetHeightErrorAngle |
| `0x09` | GetStartPix | `0x36` | GetHeightErrorEnable |
| `0x0a` | GetColOffset | `0x37` | GetCollimationMode |
| `0x0b` | GetMeasure (24 B) | `0x39` | GetContrast |
| `0x0c` | CaptureImage / CaptureMeasure | `0x3a` | GetInverseStaff |
| `0x0d` | GetTemperature (float) | `0x3b` | GetRecording |
| `0x0e` | GetTiltValue | `0x3c` | GetRounding |
| `0x0f` | GetPwrStatus | `0x3d` | GetUnit |
| `0x10` | GetTiltOffset | `0x40` | GetServiceCode |
| `0x11` | GetTemperatureOffset | `0x44` | GetPCBAVersion |
| `0x12` | GetTemperatureAmplf | `0x45` | GetVariantType |
| `0x13` | GetHwVersion | `0x49` | GetMinTemp |
| `0x14` | GetTiltSensor | `0x4a` | GetMaxTemp |
| `0x15` | GetTiltSensorType | `0x4b` | GetReleasedFlag |
| `0x16` | GetTempSensor | `0x4c` | GetLanguage |
| `0x17` | GetTempSensorType | `0x4d` | GetAverageNr |
| `0x18` | GetButton | `0x23` | GetCrossHair |
| `0x19` | GetButtonType | `0x28` | GetNewMeasure (24 B) |
| | | `0x29` | GetMeasureImage |

`Set*` counterparts exist for most of these. They were *not* traced and are not
implemented here — this project only reads.

---

## 5. File commands — **verified**

File operations use a **12-byte header** instead of the 4-byte command word:

```
offset 0   uint32  0x00000008     command class
offset 4   uint8   op
offset 5   uint8   0x01           constant
offset 6   uint16  0x0000         padding
offset 8   uint32  param          meaning depends on op
```

| op | meaning |
|---|---|
| `1` | read a file |
| `2` | get file size |
| `3` | number of files |
| `8` | fetch directory |
| `4` | **writes TO the instrument** — see the warning below |

A 12-byte name field is used for filenames, padded with NUL bytes. Names
observed are exactly 12 characters (`E_RECORD.TXT`), so padding rarely applies.

### List the directory

```
-> header(op=3)
<- uint32  n                       number of files
-> header(op=8, param = n*13 + 1)
<- n*13 + 1 bytes                  directory; 13 bytes per entry
                                   (12-byte name + 1 separator byte, 0x20)
```

`IUSB.dll` asks for `n*13 + 3` bytes; a real instrument returns `n*13 + 1` and
the read simply times out on the last two. Treat a short read as success.

### File size

```
-> header(op=2)
<- 4 bytes                         acknowledgement (observed: ff 0f 00 00)
-> uint32 12  +  12-byte name
<- uint32 size
```

### Read a file

```
-> header(op=1)
<- 4 bytes                         acknowledgement
-> uint32 12  +  12-byte name
<- size bytes, delivered in blocks of up to 0x8000
```

### ⚠ `op = 4` writes to the instrument

The `IUSB.dll` export is called `USBDownLoad`, but "download" there means
*download into the device*. It sends a header with `op = 4` followed by the
payload in 32 KiB blocks — the firmware/file **upload** path. Do not invoke it
while exploring. This project never issues it.

---

## 6. Files in instrument memory — **verified**

```
E_RECORD.TXT     measurement records          <- the one you want
E_CONFIG.TXT     instrument configuration
SPLTABLE.TXT     staff / split table
FONTPAGE.TXT     display font page
LAYOUTSS.TXT     display layout
```

### `E_RECORD.TXT` format

Plain text, tab-separated, one header line then one line per record:

```
ArrayNo	PtNo	Height	Distance	StaffType	ReferNo	MeasType	IsReferNo	ReducedLevel	D.Elv
     1	       1	1415.220	5664.806	2	       -	61	1	175513.000	  0.000
     2	       2	1548.370	25077.559	2	       -	62	1	175379.850	  0.000
```

* Linear values are **millimetres** — `175513.000` is 175.513 m.
* `MeasType` distinguishes the sighting kind (values 61/62/63 seen in
  BF line levelling); the exact mapping was not needed and is *inferred* only.
* `StaffType` 2 = upright in the observed data.

---

## 7. The trap: GSI ASCII commands are RS232-only

Leica's documentation that ships with the Data Loader describes an ASCII
command set — `GET/I/WI13`, `CONF/30`, `SET/30/0`, replies such as `0030/0000`
and warnings like `@W400`. **Those belong to the RS232 interface.** Sent over
the USB bulk endpoint they produce no reply at all, which is easily mistaken
for a broken cable or a dead instrument.

Over USB, only the binary protocol above applies.

---

## 8. How this was derived

`IUSB.dll` is a 32-bit user-mode DLL with a 12 KB `.text` section, 160 exports
and imports limited to `CreateFileA`, `ReadFile`, `WriteFile`, `CloseHandle`,
`Sleep` and four `SetupDi*` functions. That import list alone shows the whole
protocol must live in the exported functions rather than in a driver.

Relevant addresses (image base `0x10000000`):

| RVA | what |
|---|---|
| `0x114d` | opens a pipe by name via `SetupDi*` + `CreateFileA` |
| `0x11a0` | write helper — `Sleep(200)` then `WriteFile` |
| `0x11ea` | read helper — `Sleep(75)` then `ReadFile` |
| `0x122d` | `transact()` — fixed-length request/response |
| `0x12cf` | `USBInit` |
| `0x35fd` | `USBDownLoad` — **writes to the instrument** |
| `0x37f9` | `USBFileList` |
| `0x38b5` | `USBGetFileSize` |
| `0x393e` | `USBGetFile` |

The helper scripts used are included: `tools/exports.py` (export table),
`tools/disasm.py` (annotated disassembly), `tools/opcodes.py` (command table).
They read a copy of `IUSB.dll` that you must supply yourself from your own
Data Loader installation; no Leica file is distributed with this project.
