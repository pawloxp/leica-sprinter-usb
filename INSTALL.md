<img src="assets/logo_dbg.png" alt="DBG" width="90" align="right">

# Installation and use

Written for someone who just wants to get their measurements off the instrument
and does not need to know how any of this works.

**🇵🇱 Wersja polska: [INSTALL.pl.md](INSTALL.pl.md)**

Steps 1 and 2 are done **once per computer**. After that you start at step 3.
First time through takes about fifteen minutes; every time after that, a minute.

---

## What you need

* a Sprinter 150M or 250M
* the Sprinter USB cable (the one that goes into the battery compartment)
* a Windows 10 or 11 computer
* administrator rights — for step 2 only

---

## Step 1. Connect and switch on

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

## Step 2. The WinUSB driver — once per computer

Windows has to bind the Sprinter to the **WinUSB** driver. The tool for that is
**Zadig**: a single free program that does not install itself, you just run it.

1. Download Zadig from **https://zadig.akeo.ie/** and run it. Accept the
   administrator prompt.
2. In the **Options** menu, tick **List All Devices**.
3. In the drop-down at the top, select **Sprinter**.
4. In the target box on the right (the one with ▲▼ arrows), choose **WinUSB**.
5. Click **Install Driver** / **Replace Driver**.
6. Wait for the confirmation, then close Zadig.

That is all. This affects the Sprinter only and changes nothing else on the
computer.

> **Note:** after this, Leica's own *Sprinter Data Loader* will no longer see the
> instrument on this computer. If it was working for you and you want it back,
> see *Going back to Leica's software* at the end.

---

## Step 3. Get the program

Download **`SprinterDownload.exe`** from the **Releases** page of this
repository. Anywhere is fine — the desktop works.

**Windows will probably warn you about an unknown publisher.** That is expected:
the program is not code-signed, because we are a survey office rather than a
software vendor. Click **More info → Run anyway**.

If you would rather check the file first, open PowerShell in the download folder:

```powershell
Get-FileHash .\SprinterDownload.exe -Algorithm SHA256
```

The result must match the checksum published with the release. You can also
build the program yourself from source — see `build_exe.bat`.

---

## Step 4. Download the data

1. Make sure the Sprinter is **connected and switched on**, with the USB icon
   on its display.
2. Run **`SprinterDownload.exe`**.
3. You should see the instrument identified at the top, for example:

   ```
   Instrument: Sprinter250  s/n 2xxxxxx  firmware P08.07.05
   ```

4. Type **`1`** and press Enter — *Download measurement data*.
5. Wait. A full day of levelling takes some seconds.

**Do not unplug the cable or switch the instrument off while it is downloading.**

> Prefer Polish? Run it as `SprinterDownload.exe --lang pl`.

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

| What you see | What to do |
|---|---|
| `No Sprinter found on USB` | Check in order: cable seated, instrument **switched on**, USB icon on the display. The usual cause is a powered-down instrument — the Sprinter switches itself off after 15 minutes idle. |
| `Windows has bound it to the '...' driver` | Step 2 was not done, or did not take. Repeat it with Zadig. |
| `The instrument did not answer` | Close Leica's Sprinter Data Loader if it is open. Unplug the cable, wait five seconds, plug it back in. |
| The window closes immediately | Run it from a command prompt so you can read the message, and include that message in your report. |
| SmartScreen warning | "More info" → "Run anyway". The file is unsigned — see step 3. |

Still stuck? Open an issue and include: instrument model, Windows version and
the **exact message** you saw.

---

## Going back to Leica's software

If Leica's *Sprinter Data Loader* used to work on this computer and you want it
back, reinstall Leica's driver:

```
Sprinter_DataLoader\Drivers\amd64\dpinst.exe      (run as administrator)
```

This only helps where Leica's driver can load at all — older systems, or Secure
Boot switched off. On a clean Windows 11 install with Secure Boot it ends in
**Code 39** in Device Manager, which is the reason this tool exists.

---

<sub>Dolnośląskie Biuro Geodezyjne · MIT licence · runs entirely locally, makes no
network connections and sends nothing anywhere.</sub>
