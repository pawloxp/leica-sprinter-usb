#!/usr/bin/env python3
"""
Leica Sprinter 150M/250M - data download over WinUSB.

Speaks the instrument's native binary USB protocol directly, so it does NOT need
Leica's original kernel driver (usbsamp.sys). That driver is cross-signed with a
2010 certificate and is rejected by Windows 10/11 installations that have Secure
Boot enabled, which makes the official Sprinter Data Loader unusable there.

Protocol was reconstructed by disassembling Leica's user-mode IUSB.dll.
See PROTOCOL.md for the full description.

License: MIT
"""

from __future__ import annotations

import argparse
import csv
import datetime as _dt
import os
import struct
import sys
import time
from typing import Iterable, NamedTuple

__version__ = "1.0.1"
__author__ = "Dolnoslaskie Biuro Geodezyjne (DBG)"
__license__ = "MIT"

VID = 0x0919
PID = 0x0100
EP_OUT = 0x02   # bulk OUT - commands   (IUSB.dll: "PIPE01")
EP_IN = 0x83    # bulk IN  - responses  (IUSB.dll: "PIPE02")

# Delays are taken from IUSB.dll and are NOT optional: the instrument stays
# silent if a command arrives too soon after the previous transfer.
WRITE_DELAY = 0.200   # Sleep(0xC8) before every WriteFile
READ_DELAY = 0.075    # Sleep(0x4B) before every ReadFile

CHUNK = 0x8000        # 32 KiB, the block size IUSB.dll uses for file transfers
ENTRY_SIZE = 13       # directory entry: 12-byte name + 1 separator byte

# File-command opcodes (byte 4 of the 12-byte header)
OP_GET_FILE = 1
OP_FILE_SIZE = 2
OP_FILE_COUNT = 3
OP_UPLOAD = 4         # writes TO the instrument - never used here
OP_DIRECTORY = 8

# Simple commands: 4-byte little-endian 0x200000XX
CMD_SERIAL = 0x31
CMD_PRODUCT_NAME = 0x2F
CMD_PRODUCT_TYPE = 0x30
CMD_SOFTWARE_VER = 0x2A
CMD_TEMPERATURE = 0x0D

DATA_FILE = "E_RECORD.TXT"

# Exit codes, so a wrapper script can act on the result without parsing text.
EXIT_OK = 0
EXIT_FAILED = 1
EXIT_NO_DEVICE = 2      # nothing on USB: unplugged, or switched off
EXIT_WRONG_DRIVER = 3   # present, but not bound to WinUSB
EXIT_NO_ANSWER = 4      # bound correctly, but the instrument stays silent


# --------------------------------------------------------------------------
# Messages (English / Polish)
# --------------------------------------------------------------------------

MESSAGES = {
    "en": {
        "title": "Leica Sprinter - data download",
        "connected": "Instrument: {name}  s/n {serial}  firmware {fw}",
        "no_device": (
            "No Sprinter found on USB.\n\n"
            "Check, in this order:\n"
            "  1. The USB cable is plugged into the socket inside the battery\n"
            "     compartment (the battery holder must be taken out).\n"
            "  2. The instrument is switched ON.\n"
            "  3. The display shows the USB icon and the instrument beeped twice.\n"
            "     If not, switch it off and on again with the cable connected.\n"
        ),
        "wrong_driver": (
            "The Sprinter is connected but Windows has bound it to the '{svc}' driver.\n"
            "This tool needs the WinUSB driver.\n\n"
            "Run the driver setup once - see INSTALL.md, section 'Driver'.\n"
        ),
        "busy": (
            "The instrument did not answer.\n\n"
            "Close Leica's Sprinter Data Loader if it is running, then unplug the\n"
            "cable, wait five seconds, plug it back in and try again.\n"
        ),
        "menu": "What would you like to do?",
        "menu_1": "Download measurement data  (this is what you normally want)",
        "menu_2": "Show what is stored in the instrument",
        "menu_3": "Download every file from the instrument",
        "menu_4": "Instrument information",
        "menu_0": "Quit",
        "choice": "Choice",
        "downloading": "Downloading {name} ({size} bytes)...",
        "progress": "  {done} of {total} bytes",
        "saved": "Saved:",
        "rows": "{n} measurement rows, {p} distinct point numbers",
        "done_hint": (
            "\nOpen the .csv file in Excel. Linear values are in MILLIMETRES\n"
            "(175513.000 means 175.513 m).\n\n"
            "Copy this folder somewhere safe before you clear the instrument memory."
        ),
        "memory": "Instrument memory:",
        "info_model": "Model",
        "info_serial": "Serial",
        "info_firmware": "Firmware",
        "info_temp": "Temperature",
        "press_enter": "Press Enter to close...",
        "aborted": "Cancelled.",
        "empty": "The instrument reports no stored data.",
    },
    "pl": {
        "title": "Leica Sprinter - pobieranie danych",
        "connected": "Przyrzad: {name}  nr {serial}  firmware {fw}",
        "no_device": (
            "Nie znaleziono Sprintera na USB.\n\n"
            "Sprawdz po kolei:\n"
            "  1. Kabel USB jest wpiety w gniazdo w komorze baterii\n"
            "     (pojemnik z bateriami musi byc wyjety).\n"
            "  2. Przyrzad jest WLACZONY.\n"
            "  3. Na ekranie widac ikone USB, a przyrzad piknal dwa razy.\n"
            "     Jesli nie - wylacz go i wlacz ponownie przy podpietym kablu.\n"
        ),
        "wrong_driver": (
            "Sprinter jest podlaczony, ale Windows przypisal mu sterownik '{svc}'.\n"
            "To narzedzie wymaga sterownika WinUSB.\n\n"
            "Uruchom jednorazowo instalacje sterownika - patrz INSTALL.md, sekcja 'Sterownik'.\n"
        ),
        "busy": (
            "Przyrzad nie odpowiedzial.\n\n"
            "Zamknij Sprinter Data Loader, jesli jest uruchomiony, potem odlacz\n"
            "kabel, odczekaj piec sekund, podlacz ponownie i sprobuj jeszcze raz.\n"
        ),
        "menu": "Co chcesz zrobic?",
        "menu_1": "Pobierz dane pomiarowe  (zwykle o to chodzi)",
        "menu_2": "Pokaz, co jest zapisane w przyrzadzie",
        "menu_3": "Pobierz wszystkie pliki z przyrzadu",
        "menu_4": "Informacje o przyrzadzie",
        "menu_0": "Zakoncz",
        "choice": "Wybor",
        "downloading": "Pobieram {name} ({size} bajtow)...",
        "progress": "  {done} z {total} bajtow",
        "saved": "Zapisano:",
        "rows": "{n} wierszy pomiarowych, {p} roznych numerow punktow",
        "done_hint": (
            "\nOtworz plik .csv w Excelu. Wartosci liniowe sa w MILIMETRACH\n"
            "(175513.000 oznacza 175,513 m).\n\n"
            "Skopiuj ten folder w bezpieczne miejsce, zanim wyczyscisz pamiec przyrzadu."
        ),
        "memory": "Pamiec przyrzadu:",
        "info_model": "Model",
        "info_serial": "Nr seryjny",
        "info_firmware": "Firmware",
        "info_temp": "Temperatura",
        "press_enter": "Nacisnij Enter, aby zamknac...",
        "aborted": "Przerwano.",
        "empty": "Przyrzad zglasza brak zapisanych danych.",
    },
}


def detect_language() -> str:
    """English by default. Other languages are opt-in via --lang or SPRINTER_LANG."""
    env = os.environ.get("SPRINTER_LANG", "").lower()
    if env in MESSAGES:
        return env
    return "en"


class Translator:
    def __init__(self, lang: str):
        self.lang = lang if lang in MESSAGES else "en"

    def __call__(self, key: str, **kw) -> str:
        text = MESSAGES[self.lang].get(key) or MESSAGES["en"].get(key, key)
        return text.format(**kw) if kw else text


# --------------------------------------------------------------------------
# Errors
# --------------------------------------------------------------------------

class SprinterError(Exception):
    """Base class for all failures this module reports."""


class DeviceNotFound(SprinterError):
    pass


class WrongDriver(SprinterError):
    def __init__(self, service: str):
        super().__init__(f"device bound to '{service}' instead of WinUSB")
        self.service = service


class NoResponse(SprinterError):
    pass


# --------------------------------------------------------------------------
# Driver check (Windows only, best effort)
# --------------------------------------------------------------------------

def bound_driver() -> str | None:
    """Return the driver service Windows bound to the Sprinter, or None."""
    if sys.platform != "win32":
        return None
    try:
        import winreg
    except ImportError:
        return None
    key_path = r"SYSTEM\CurrentControlSet\Enum\USB\VID_0919&PID_0100"
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key_path) as root:
            i = 0
            while True:
                try:
                    child = winreg.EnumKey(root, i)
                except OSError:
                    return None
                try:
                    with winreg.OpenKey(root, child) as sub:
                        return str(winreg.QueryValueEx(sub, "Service")[0])
                except OSError:
                    i += 1
    except OSError:
        return None


class FileEntry(NamedTuple):
    name: str
    raw: bytes


# --------------------------------------------------------------------------
# Device
# --------------------------------------------------------------------------

class Sprinter:
    """A connected Leica Sprinter. Use as a context manager."""

    def __init__(self, verbose: bool = False):
        self.verbose = verbose
        self._dev = None
        self._usb = None

    # -- lifecycle ---------------------------------------------------------

    def __enter__(self) -> "Sprinter":
        self.open()
        return self

    def __exit__(self, *exc) -> None:
        self.close()

    def open(self) -> None:
        import usb.core
        import usb.util
        self._usb = usb.util

        backend = None
        try:
            import libusb_package
            backend = libusb_package.get_libusb1_backend()
        except Exception:
            pass

        dev = usb.core.find(idVendor=VID, idProduct=PID, backend=backend)
        if dev is None:
            svc = bound_driver()
            if svc and svc.lower() != "winusb":
                raise WrongDriver(svc)
            raise DeviceNotFound()

        svc = bound_driver()
        if svc and svc.lower() != "winusb":
            raise WrongDriver(svc)

        try:
            dev.set_configuration()
        except usb.core.USBError:
            pass          # already configured - normal on re-open
        usb.util.claim_interface(dev, 0)
        for ep in (EP_OUT, EP_IN):
            try:
                dev.clear_halt(ep)
            except usb.core.USBError:
                pass
        self._dev = dev
        self._prime()

    def close(self) -> None:
        if self._dev is not None and self._usb is not None:
            try:
                self._usb.release_interface(self._dev, 0)
                self._usb.dispose_resources(self._dev)
            except Exception:
                pass
        self._dev = None

    # -- raw transfers -----------------------------------------------------

    def _write(self, data: bytes) -> None:
        import usb.core
        time.sleep(WRITE_DELAY)
        try:
            sent = self._dev.write(EP_OUT, data, timeout=5000)
        except usb.core.USBError as exc:
            raise NoResponse(f"write failed: {exc}") from exc
        if sent != len(data):
            raise NoResponse(f"short write: {sent}/{len(data)} bytes")

    def _read(self, count: int, timeout: int = 15000) -> bytes:
        """Read up to `count` bytes. Returns early on a short packet."""
        import usb.core
        time.sleep(READ_DELAY)
        buf = bytearray()
        while len(buf) < count:
            want = count - len(buf)
            try:
                chunk = self._dev.read(EP_IN, want, timeout=timeout)
            except usb.core.USBError:
                break            # timeout - hand back whatever arrived
            if not len(chunk):
                break
            buf += bytearray(chunk)
            if len(chunk) < 64:
                break            # short packet ends the transfer
        return bytes(buf)

    # -- simple commands ---------------------------------------------------

    def _prime(self) -> None:
        """Absorb the first transaction, which the instrument always ignores.

        Freshly opened pipes swallow one command: it is written successfully but
        never answered. Every transaction after that behaves normally. Sending a
        harmless read here means callers never see the quirk.
        """
        try:
            self._simple(CMD_SERIAL, 16, retry=False)
        except SprinterError:
            pass

    def _simple(self, opcode: int, length: int, retry: bool = True) -> bytes:
        self._write(struct.pack("<I", 0x20000000 | opcode))
        data = self._read(length)
        if not data and retry:
            data = self._simple(opcode, length, retry=False)
        return data

    def _text(self, opcode: int) -> str:
        """Text replies are uint16 length followed by ASCII."""
        raw = self._simple(opcode, 64)
        if len(raw) < 2:
            raise NoResponse("no reply to text command")
        n = struct.unpack_from("<H", raw, 0)[0]
        return raw[2:2 + n].decode("latin1").strip()

    @property
    def serial(self) -> str:
        return self._text(CMD_SERIAL)

    @property
    def product_name(self) -> str:
        return self._text(CMD_PRODUCT_NAME)

    @property
    def firmware(self) -> str:
        return self._text(CMD_SOFTWARE_VER)

    @property
    def temperature(self) -> float:
        raw = self._simple(CMD_TEMPERATURE, 4)
        return struct.unpack("<f", raw[:4])[0] if len(raw) >= 4 else float("nan")

    # -- file commands -----------------------------------------------------

    @staticmethod
    def _header(op: int, param: int = 0) -> bytes:
        return struct.pack("<IBBHI", 8, op, 1, 0, param)

    def file_count(self) -> int:
        self._write(self._header(OP_FILE_COUNT))
        reply = self._read(4)
        if len(reply) < 4:
            raise NoResponse("no reply to file-count command")
        return struct.unpack("<I", reply[:4])[0]

    def file_list(self) -> list[FileEntry]:
        n = self.file_count()
        if n == 0:
            return []
        if n > 500:
            raise SprinterError(f"implausible file count: {n}")
        total = n * ENTRY_SIZE + 1
        self._write(self._header(OP_DIRECTORY, total))
        data = self._read(total + 2)
        entries: list[FileEntry] = []
        for i in range(0, min(len(data), n * ENTRY_SIZE) - ENTRY_SIZE + 1, ENTRY_SIZE):
            raw = data[i:i + ENTRY_SIZE]
            name = raw[:12].split(b"\0")[0].decode("latin1", "replace").strip()
            if name:
                entries.append(FileEntry(name, raw))
        return entries

    def file_size(self, name: str) -> int:
        padded = name.encode("latin1")[:12].ljust(12, b"\0")
        self._write(self._header(OP_FILE_SIZE))
        self._read(4)
        self._write(struct.pack("<I", 12) + padded)
        reply = self._read(16)
        if len(reply) < 4:
            raise NoResponse(f"no size returned for {name}")
        return struct.unpack_from("<I", reply, 0)[0]

    def get_file(self, name: str, size: int | None = None, progress=None) -> bytes:
        if size is None:
            size = self.file_size(name)
        padded = name.encode("latin1")[:12].ljust(12, b"\0")
        self._write(self._header(OP_GET_FILE))
        self._read(4)
        self._write(struct.pack("<I", 12) + padded)

        out = bytearray()
        remaining = size
        while remaining > 0:
            chunk = self._read(min(CHUNK, remaining), timeout=20000)
            if not chunk:
                break
            out += chunk
            remaining -= len(chunk)
            if progress:
                progress(len(out), size)
        return bytes(out)


# --------------------------------------------------------------------------
# Saving
# --------------------------------------------------------------------------

def default_output_dir() -> str:
    base = os.path.join(os.path.expanduser("~"), "Documents", "Sprinter")
    return base


def save_record(data: bytes, out_dir: str, stem: str = "E_RECORD") -> list[str]:
    """Write the raw bytes plus a UTF-8 text and a semicolon CSV rendering."""
    os.makedirs(out_dir, exist_ok=True)
    stamp = _dt.datetime.now().strftime("%Y-%m-%d_%H%M")
    written: list[str] = []

    raw_path = os.path.join(out_dir, f"{stem}_{stamp}.raw.txt")
    with open(raw_path, "wb") as fh:
        fh.write(data)
    written.append(raw_path)

    text = data.decode("latin1")
    lines = [ln for ln in text.splitlines()]

    txt_path = os.path.join(out_dir, f"{stem}_{stamp}.txt")
    with open(txt_path, "w", encoding="utf-8", newline="\r\n") as fh:
        fh.write("\n".join(lines))
    written.append(txt_path)

    csv_path = os.path.join(out_dir, f"{stem}_{stamp}.csv")
    with open(csv_path, "w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.writer(fh, delimiter=";")
        for line in lines:
            if line.strip():
                writer.writerow([c.strip() for c in line.split("\t")])
    written.append(csv_path)

    return written


def record_stats(data: bytes) -> tuple[int, int]:
    lines = [ln for ln in data.decode("latin1").splitlines() if ln.strip()]
    rows = lines[1:] if lines else []
    points = set()
    for line in rows:
        parts = line.split("\t")
        if len(parts) > 1:
            points.add(parts[1].strip())
    return len(rows), len(points)


# --------------------------------------------------------------------------
# Command line / interactive front end
# --------------------------------------------------------------------------

def _print_error(exc: SprinterError, t: Translator) -> None:
    if isinstance(exc, WrongDriver):
        print("\n" + t("wrong_driver", svc=exc.service))
    elif isinstance(exc, DeviceNotFound):
        print("\n" + t("no_device"))
    elif isinstance(exc, NoResponse):
        print("\n" + t("busy"))
    else:
        print(f"\n{exc}")


def action_download(dev: Sprinter, t: Translator, out_dir: str) -> None:
    size = dev.file_size(DATA_FILE)
    if size <= 0:
        print(t("empty"))
        return
    print(t("downloading", name=DATA_FILE, size=size))

    last = [0]

    def progress(done: int, total: int) -> None:
        if done - last[0] >= CHUNK or done == total:
            print(t("progress", done=done, total=total))
            last[0] = done

    data = dev.get_file(DATA_FILE, size, progress)
    paths = save_record(data, out_dir)
    rows, points = record_stats(data)

    print(f"\n{t('rows', n=rows, p=points)}")
    print(f"\n{t('saved')}")
    for path in paths:
        print(f"  {path}")
    print(t("done_hint"))


def action_list(dev: Sprinter, t: Translator) -> None:
    entries = dev.file_list()
    print(f"\n{t('memory')}")
    for entry in entries:
        try:
            size = dev.file_size(entry.name)
            print(f"  {entry.name:14} {size:>10} B")
        except SprinterError:
            print(f"  {entry.name:14}          ?")


def action_all(dev: Sprinter, t: Translator, out_dir: str) -> None:
    entries = dev.file_list()
    os.makedirs(out_dir, exist_ok=True)
    stamp = _dt.datetime.now().strftime("%Y-%m-%d_%H%M")
    target = os.path.join(out_dir, f"all_files_{stamp}")
    os.makedirs(target, exist_ok=True)
    for entry in entries:
        try:
            size = dev.file_size(entry.name)
            print(t("downloading", name=entry.name, size=size))
            blob = dev.get_file(entry.name, size)
            with open(os.path.join(target, entry.name), "wb") as fh:
                fh.write(blob)
        except SprinterError as exc:
            print(f"  ! {entry.name}: {exc}")
    print(f"\n{t('saved')}\n  {target}")


def action_info(dev: Sprinter, t: Translator) -> None:
    print()
    print(f"  {t('info_model'):16} {dev.product_name}")
    print(f"  {t('info_serial'):16} {dev.serial}")
    print(f"  {t('info_firmware'):16} {dev.firmware}")
    print(f"  {t('info_temp'):16} {dev.temperature:.1f} C")


def interactive(dev: Sprinter, t: Translator, out_dir: str) -> None:
    while True:
        print()
        print(t("menu"))
        print(f"  1. {t('menu_1')}")
        print(f"  2. {t('menu_2')}")
        print(f"  3. {t('menu_3')}")
        print(f"  4. {t('menu_4')}")
        print(f"  0. {t('menu_0')}")
        try:
            choice = input(f"\n{t('choice')}: ").strip()
        except (EOFError, KeyboardInterrupt):
            return
        try:
            if choice == "1":
                action_download(dev, t, out_dir)
            elif choice == "2":
                action_list(dev, t)
            elif choice == "3":
                action_all(dev, t, out_dir)
            elif choice == "4":
                action_info(dev, t)
            elif choice == "0":
                return
        except SprinterError as exc:
            _print_error(exc, t)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Download measurement data from a Leica Sprinter 150M/250M over WinUSB.")
    parser.add_argument("--list", action="store_true", help="list files stored in the instrument")
    parser.add_argument("--get", metavar="NAME", help="download a single file by name")
    parser.add_argument("--all", action="store_true", help="download every file")
    parser.add_argument("--info", action="store_true", help="show instrument information")
    parser.add_argument("--check", action="store_true",
                        help="test the connection and exit with a status code "
                             "(0 ready, 2 not found, 3 wrong driver, 4 no answer)")
    parser.add_argument("--out", metavar="DIR", default=None, help="output directory")
    parser.add_argument("--lang", choices=sorted(MESSAGES), default=None, help="interface language")
    parser.add_argument("--version", action="version", version=f"sprinter_usb {__version__}")
    args = parser.parse_args(argv)

    t = Translator(args.lang or detect_language())
    out_dir = args.out or default_output_dir()
    batch = args.list or args.get or args.all or args.info or args.check

    if args.check:
        # Quiet, machine-readable: a setup script branches on the exit code.
        try:
            with Sprinter() as dev:
                print(f"OK  {dev.product_name}  {dev.firmware}")
                return EXIT_OK
        except WrongDriver as exc:
            print(f"WRONG_DRIVER  {exc.service}")
            return EXIT_WRONG_DRIVER
        except DeviceNotFound:
            print("NO_DEVICE")
            return EXIT_NO_DEVICE
        except NoResponse:
            print("NO_ANSWER")
            return EXIT_NO_ANSWER
        except SprinterError as exc:
            print(f"FAILED  {exc}")
            return EXIT_FAILED

    print()
    print("  " + r"  ___  ")
    print("  " + r" |   \  " + f"  {t('title')}")
    print("  " + r" | |) | " + f"  v{__version__}  -  {__license__} licence, open source")
    print("  " + r" |___/  " + f"  {__author__}")
    print("  " + r" /   \  ")
    print()
    print("  " + "-" * 62)

    try:
        with Sprinter() as dev:
            print(t("connected", name=dev.product_name, serial=dev.serial, fw=dev.firmware))
            if args.info:
                action_info(dev, t)
            if args.list:
                action_list(dev, t)
            if args.get:
                data = dev.get_file(args.get)
                paths = save_record(data, out_dir, stem=args.get.replace(".", "_"))
                print(f"\n{t('saved')}")
                for path in paths:
                    print(f"  {path}")
            if args.all:
                action_all(dev, t, out_dir)
            if not batch:
                interactive(dev, t, out_dir)
    except SprinterError as exc:
        _print_error(exc, t)
        if not batch:
            input(f"\n{t('press_enter')}")
        return 1
    except KeyboardInterrupt:
        print(f"\n{t('aborted')}")
        return 130

    if not batch:
        input(f"\n{t('press_enter')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
