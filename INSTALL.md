<img src="assets/logo_dbg.png" alt="DBG" width="90" align="right">

# Installation and use

Written for someone who just wants their measurements off the instrument and does
not need to know how any of this works. A few minutes the first time, about a
minute after that.

**🇵🇱 Wersja polska: [INSTALL.pl.md](INSTALL.pl.md)**

---

## What you need

* a Sprinter 150M or 250M
* the Sprinter USB cable (the one that goes into the battery compartment)
* a Windows 10 or 11 computer
* administrator rights — once, for a single step that runs itself

---

## Step 1. Get the package

Download **`SprinterDownload-win64.zip`** from the **Releases** page and unpack it
anywhere. The desktop is fine. Inside:

```
SprinterDownload.exe    the program itself
SETUP.bat               this is what you run
driver\                 the WinUSB driver package
INSTALL.md              this guide
```

> **Windows will probably warn about an unknown publisher.** That is expected: the
> program is not code-signed, because we are a survey office rather than a software
> vendor. Click **More info → Run anyway**.
>
> To check the file first, open PowerShell in the folder and run
> `Get-FileHash .\SprinterDownload.exe -Algorithm SHA256`. The result must match
> the checksum published with the release. You can also build it yourself from
> source — see `build_exe.bat`.

---

## Step 2. Connect and switch on

1. **Take out the battery holder.** The socket is underneath it, inside the
   battery compartment. With the cable connected the Sprinter runs on USB power;
   it cannot run on batteries at the same time.
2. Plug the cable into the Sprinter and into the computer.
3. **Switch the Sprinter on.**
4. Check the display: a **USB icon** should appear and the instrument should
   **beep twice**.

> No icon? Switch the instrument off and on again with the cable connected.
> Sometimes it takes a second attempt — Leica's own manual says the same.

---

## Step 3. Run `SETUP.bat`

That is the whole procedure. This one file:

1. asks the program whether it can reach the instrument,
2. installs the WinUSB driver if it is missing — this is the only step that asks
   for administrator rights, so accept the prompt,
3. starts the program.

When the menu appears, type **`1`** and press Enter — *Download measurement data*.

**Do not unplug the cable or switch the instrument off while it is downloading.**
A full day of levelling takes some seconds.

> Prefer Polish? Run `SprinterDownload.exe --lang pl`.

---

## Where the data goes

Into **`Documents\Sprinter`**. Three files are written:

| File | What for |
|---|---|
| `E_RECORD_<date>.csv` | **open this one in Excel** |
| `E_RECORD_<date>.txt` | the same records as plain text |
| `E_RECORD_<date>.raw.txt` | an exact, untouched copy from the instrument |

### Reading the numbers

Linear values are in **millimetres**. `175513.000` means **175.513 m**.

### Before you clear the instrument memory

1. Open the `.csv` and check it against your field book — the number of points
   and a few heights.
2. **Copy the folder somewhere else** — cloud, network drive, USB stick.

Only then clear the instrument. This program never changes anything on the
Sprinter, so your data stays there until you delete it yourself.

---

## When something does not work

`SETUP.bat` works out which of these it is and tells you. The same in a table:

| What you see | What to do |
|---|---|
| `No Sprinter found on USB` | Cable seated, instrument **switched on**, USB icon on the display. The usual cause is a powered-down instrument — the Sprinter switches itself off after 15 minutes idle. |
| `The instrument is connected but uses the wrong driver` | Accept the administrator prompt; the driver install takes a moment. |
| `The instrument did not answer` | Close Leica's Sprinter Data Loader if it is open. Unplug the cable, wait five seconds, plug it back in. |
| `The automatic driver installation did not take` | See below — do the driver step once by hand. |

### Fallback: the driver by hand, with Zadig

If the automatic install did not take, do it once yourself — four clicks:

1. Download and run **https://zadig.akeo.ie/** (accept the elevation prompt).
2. **Options → List All Devices**.
3. Pick **Sprinter** in the drop-down, choose **WinUSB** in the box on the right.
4. Press **Install Driver**, close Zadig and run `SETUP.bat` again.

Still stuck? Open an issue and include: instrument model, Windows version and the
**exact message** you saw.

---

## Going back to Leica's software

Binding the instrument to WinUSB means Leica's own *Sprinter Data Loader* will no
longer see it on this computer. If it was working for you and you want it back:

```
Sprinter_DataLoader\Drivers\amd64\dpinst.exe      (run as administrator)
```

This only helps where Leica's driver can load at all — older systems, or Secure
Boot switched off. On a clean Windows 11 install with Secure Boot it ends in
**Code 39** in Device Manager, which is the reason this tool exists.

---

<sub>Dolnośląskie Biuro Geodezyjne · MIT licence · runs entirely locally, makes no
network connections and sends nothing anywhere.</sub>
