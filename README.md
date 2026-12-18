# ATSAME51J20A bootloader backup / restore scripts

Two command-line scripts that use [pyOCD](https://pyocd.io) and an **MPLAB Snap running CMSIS-DAP v2
firmware** to save, erase and restore the 16 KB bootloader of an **ATSAME51J20A** and manage its
**BOOTPROT** fuse.

| Script | What it does |
|---|---|
| `remove-bootloader_clear-bootprot_erase-chip.py` | Saves the bootloader (first 16 KB) and the fuses to files, sets BOOTPROT to 0 KB, unlocks all flash regions, erases all 1 MB of flash |
| `erase-chip_program-bootloader_set-bootprot.py` | Erases all 1 MB of flash, programs a saved 16 KB bootloader at `0x00000000`, sets BOOTPROT to 16 KB, resets the chip and lets it run. With `--copy-uf2` it then also installs CircuitPython |
| `copy-uf2_to_pykitboot.py` | Copies the CircuitPython UF2 in `firmware/` to the board's **PYKITBOOT** USB drive and checks CircuitPython starts with that exact build. Uses USB only, so it needs neither pyOCD nor the Snap |

Scripts 1 and 2 **switch the Snap's firmware for you**:

- **Before pyOCD connects:** the Snap goes to CMSIS-DAP v2 firmware.
- **Afterwards:** it goes back to MPLAB firmware, even if the script fails or you answer "no" at the prompt.

So the Snap is always left ready for MPLAB for VS Code and MPLAB X, which only work with the MPLAB firmware. See [The Snap's two firmwares](#the-snaps-two-firmwares).

`same51_nvm.py` (pyOCD code shared by the first two scripts), `snap_firmware.py` (the Snap
firmware switching), `pykitboot_uf2.py` (the UF2 copy code) and `env_check.py` (start-up
checks) are helper modules. **Keep all the files and the `firmware/` folder together.**

---

## Installation (once per PC, and again after updating the project)

From this folder, run:

| OS | Command |
|---|---|
| Windows | `.\install_pykit_tools.bat` |
| macOS / Linux | `./install_pykit_tools.sh` |

Type the `.\` (or `./`) as shown. It makes the shell run the file in **this** folder. Without it,
PowerShell never runs scripts from the current folder and Command Prompt may search PATH
instead, so a script with a similar name elsewhere on the PC could run. (Node.js, for example,
installs its own `install_tools.bat`, which installs Chocolatey and Visual Studio.)

What it does:

1. **Python:** finds Python 3.12, or else the newest Python 3.10 or newer (pycmsisdapswitcher
   needs 3.10). If there is none, it **asks**, then installs Python 3.12:
   * **Windows:** with winget, for the current user only (no admin rights needed).
   * **macOS:** with Homebrew.
   * **Linux:** with apt, dnf, pacman or zypper (asks for the sudo password).
2. **Virtual environment:** creates `.venv` in this folder, or reuses it if it already exists.
   Packages installed there are separate from any other Python packages on the PC, so an old
   pyOCD or pycmsisdapswitcher installed elsewhere can't interfere.
3. **Packages:** installs the tested versions from `requirements.txt` into `.venv`. Older
   versions are always replaced:
   ```bash
   python -m pip install --upgrade -r requirements.txt
   ```
4. **Device pack:** installs the SAME51 pack for pyOCD (`pyocd pack install ATSAME51J20A`),
   unless it's already installed.
5. **Linux only:** asks, then installs udev rules (`/etc/udev/rules.d/99-mplab-snap.rules`) so the
   Snap can be used without root.
6. **Check:** confirms the package versions and the [Snap packet-size workaround](#mplab-snap-packet-size-workaround).

| Option | Meaning |
|---|---|
| `--yes` | Don't ask before system changes (installing Python, udev rules) |
| `--clean` | Delete `.venv` and create it again. Use this if the check keeps failing |

The installer needs internet access, and running it again is safe.

**Windows: keep the project folder's path short** (120 characters at most), e.g. `C:\PyKit\...`.
Some files pip puts in `.venv` are about 130 characters below the project folder, and Windows
refuses paths of 260 characters or more unless long paths are enabled. The default "Extract
All" location (`Downloads\<zip name>\<zip name>`) is too long for this repo's ZIP. Without the
check, pip fails half-way with `[Errno 2] No such file or directory`. So the installer checks
the path first and stops with *"the project folder's path is too long for Windows"*.

**The scripts use `.venv` automatically.** Keep starting them with `python <script>.py`. Scripts 1
and 2 restart themselves with `.venv`'s Python. If `.venv` doesn't exist yet, they stop and tell
you to run the installer. At start-up they also check the Python, pyOCD and pycmsisdapswitcher
versions against `requirements.txt`, and name any mismatch, e.g. *"pycmsisdapswitcher 1.0.2.14
is installed; these scripts need >=2.0.2.19,<2.1"*. `copy-uf2_to_pykitboot.py` needs no packages
and runs with any Python 3.8 or newer.

**In this README, `python -m pycmsisdapswitcher …` means `.venv`'s Python:**
`.venv\Scripts\python -m pycmsisdapswitcher …` on Windows, `.venv/bin/python -m pycmsisdapswitcher …`
on macOS/Linux. This works even when pip's `Scripts` folder isn't on PATH, and it can't pick up
an old copy of pycmsisdapswitcher installed elsewhere on the PC.

**Harmless pip messages.** If you install packages by hand outside `.venv`, pip may print
messages like these. You can ignore them:
* *"Defaulting to user installation because normal site-packages is not writeable"*: pip
  installed into your user folder (e.g. `AppData\Roaming\Python\Python310\site-packages`),
  which Python searches automatically.
* *"WARNING: The script … is installed in '…\Scripts' which is not on PATH"*: only means
  commands like `pyocd` or `pycmsisdapswitcher` can't be typed on their own. The scripts don't
  need them, and the `python -m …` form always works.

### Other requirements

1. **An MPLAB Snap** on either its MPLAB or its CMSIS-DAP v2 firmware. No manual switching is needed.
   - **Other programmers:** the same job can be done with other SWD programmers (e.g. Atmel-ICE, PICkit 5, PICkit Basic), but only the Snap is supported. Wiring, firmware and any changes needed are up to you.
   - **Which firmware goes back on the Snap:** when switching back, the scripts install the MPLAB firmware from the newest Snap tool pack that MPLAB has installed (`~/.mchp_packs/Microchip/Snap_TP/<version>/firmware/snap_app.hex`). That is exactly the version MPLAB for VS Code expects, so it doesn't have to update the Snap. pycmsisdapswitcher's own copy can be older, and MPLAB then failed with *"Transmission on endpoint 2 failed"*.
   - **Internet, first switch only:** the CMSIS-DAP firmware (and, if no MPLAB Snap pack is installed, the MPLAB firmware) is downloaded from Microchip's pack server the first time it's needed and cached in `~/cmsis_switcher_cache`. After that the scripts work offline.
   - **AVR mode:** if the Snap was switched to AVR mode by Microchip Studio, the scripts report *"no MPLAB Snap found on USB"*. Connect to the Snap once in MPLAB X (this reinstalls the MPLAB firmware), or use `python -m pycmsisdapswitcher --action recover --target snap --showhowto`.
2. **Wiring**: Snap SWD pins to the target's SWD header (SWDIO = PA31, SWCLK = PA30, plus RESET,
   GND and VTG), and **the target board powered**. The Snap does not power the target.
   Close any terminal using the Snap's virtual COM port, because that port shares a pin with SWDIO.

---

## Script 1: save the bootloader, clear BOOTPROT, erase the chip

```bash
python remove-bootloader_clear-bootprot_erase-chip.py [-o PATH] [--force] [--allow-blank]
                                                      [--probe UID] [-f FREQ] [-y] [-v]
```

What it does, in order (it stops at the first failure):

1. Refuses to start if the backup files already exist (use `--force` to overwrite them).
2. Reads the first 16 KB of flash **twice** and checks the two reads are identical.
3. Checks the image looks like a bootloader: not blank, initial stack pointer inside SRAM,
   reset vector inside the first 16 KB with the Thumb bit set. If not, it **stops without saving
   or changing anything** (use `--allow-blank` to continue anyway).
4. Shows the current fuses and asks for confirmation (skip the question with `--yes`).
5. Saves two files and checks each one by reading it back:
   * `bootloader_backup.bin`: the 16 KB bootloader
   * `bootloader_backup.userpage.bin`: the whole 512-byte NVM User Page (all fuses), kept as an
     undo copy. No script writes this file back automatically.
6. Rewrites the User Page with **BOOTPROT = 0xF (0 KB)** and **all 32 flash regions unlocked**,
   keeping every other fuse bit (BOD33, WDT, SmartEEPROM, reserved factory bits) unchanged.
   It then reads the page back to check it, resets the chip, and confirms the NVM controller
   reports the new values. The write is skipped if the fuses already have these values.
7. Erases all 1 MB of main flash (`0x00000000`-`0x000FFFFF`) and checks every byte is `0xFF`.
   The User Page / fuses are not erased.

| Option | Meaning |
|---|---|
| `-o`, `--output PATH` | Bootloader backup file (default `bootloader_backup.bin` in the current folder). The fuse backup is saved next to it as `<name>.userpage.bin` |
| `--force` | Overwrite the backup files if they already exist |
| `--allow-blank` | Continue even if the bootloader area is blank or doesn't look like a valid vector table |

## Script 2: erase the chip, program the bootloader, set BOOTPROT to 16 KB

```bash
python erase-chip_program-bootloader_set-bootprot.py [-i PATH] [--probe UID] [-f FREQ] [-y] [-v]
```

What it does, in order (it stops at the first failure):

1. Checks the bootloader file is **exactly 16384 bytes** and passes the same vector-table check
   as script 1. If not, it stops before connecting to the chip.
2. Shows the current fuses and asks for confirmation (skip the question with `--yes`).
3. Sets BOOTPROT = 0xF and unlocks all regions, the same way as script 1 step 6. This is needed
   because a bootloader protected by an earlier run can't be erased.
4. Erases all 1 MB of main flash and checks every byte is `0xFF`.
5. Programs the bootloader at `0x00000000` and checks it by reading it back.
6. Sets **BOOTPROT = 0xD (16 KB)** in the User Page (all other bits unchanged) and reads it back to check.
7. Resets the chip and lets it run, then confirms the NVM controller reports BOOTPROT = 0xD.

| Option | Meaning |
|---|---|
| `-i`, `--input PATH` | Bootloader file to program (default `bootloader_backup.bin` in the current folder). Without `-i`, if `bootloader_backup.bin` is missing, the script offers to use the [factory bootloader in `firmware/`](#the-factory-bootloader-in-firmware) instead (a y/N question; `--yes` answers it yes) |
| `--copy-uf2` | After the bootloader is restored, run the UF2 copy below: wait up to 30 s for PYKITBOOT, copy `firmware/firmware.uf2` and check CircuitPython starts. The UF2 is checked before anything on the chip is changed, and the confirmation question covers the copy as well |

If your bootloader `.bin` is smaller than 16 KB, pad it with `0xFF` to exactly 16384 bytes first:
```bash
python -c "import sys; d=open(sys.argv[1],'rb').read(); assert len(d)<=16384; open(sys.argv[2],'wb').write(d+b'\xff'*(16384-len(d)))" my_bootloader.bin bootloader_padded.bin
```

## Tool 3: copy the CircuitPython UF2 to PYKITBOOT

```bash
python copy-uf2_to_pykitboot.py [--drive PATH] [--timeout SECONDS] [-y]
```

Needs only Python 3.8+ (standard library) and the board's USB port. It works on Windows,
macOS and Linux. On Linux the drive must be mounted, which desktop automounters do for you.

What it does, in order (it stops at the first failure):

1. Checks `firmware/firmware.uf2`:
   * every 512-byte block has valid UF2 magic numbers
   * the blocks are numbered 0..N-1 with no gaps
   * every block carries 256 bytes at a 256-byte-aligned address
   * every block writes inside `0x00004000`-`0x000FFFFF` (never into the 16 KB bootloader)

   It also reads the CircuitPython version line from the firmware image inside the file.
2. Finds the board's drive: a volume labelled **PYKITBOOT** whose `INFO_UF2.TXT` contains
   `Board-ID: SAME51J20A-PyKitExplorer-v0`. UF2 drives belonging to other boards are ignored.
   If there's no matching drive the tool **fails immediately**. If there are several, choose one
   with `--drive`.
3. Asks for confirmation (skip the question with `--yes`), then copies the file to the drive.
4. Waits for PYKITBOOT to disappear (the bootloader writes the flash, then resets), then for a
   new **CIRCUITPY** drive to appear. It then checks that the first line of `boot_out.txt` is
   exactly the UF2's version line.

| Option | Meaning |
|---|---|
| `--drive PATH` | PYKITBOOT drive to use: `F:` on Windows, `/Volumes/PYKITBOOT` on macOS, `/media/<user>/PYKITBOOT` on Linux. Only needed when more than one is connected |
| `--timeout SECONDS` | How long to wait for PYKITBOOT to disappear, and then for CIRCUITPY to appear (each; default 30) |
| `-y`, `--yes` | Don't ask for confirmation |

To start the bootloader by hand, double-tap the board's RESET button. The bootloader also
starts by itself when there's no application in flash, for example right after script 2.

### The UF2 in `firmware/`

`firmware/firmware.uf2` is this CircuitPython build:

| | |
|---|---|
| Version line | `Adafruit CircuitPython 10.3.2 on 2026-11-11; Microchip Curiosity CircuitPython with same51j20` |
| Board build | `microchip_curiosity_circuitpython` |
| Size / range | 1,094,656 bytes, 2138 blocks, `0x00004000`-`0x000899FF` |
| SHA-256 | `4ea5a3b5baf30aaa45fd0a1ab72492013753df0b6ee890c74265e9737911f9fb` |

To use a different build, replace `firmware/firmware.uf2` with it (keeping that name) and update
this table. The tool reads the expected version from the file, so no code changes are needed.

### The factory bootloader in `firmware/`

`firmware/bootloader-microchip_pykit_explorer-v4.0.0-2-g56ba60c.bin` is a copy of the UF2
bootloader the PyKit Explorer ships with, kept in case a student loses their
`bootloader_backup.bin`. It is byte-for-byte identical to a backup read from a board with script 1.

| | |
|---|---|
| Build | `bootloader-microchip_pykit_explorer-v4.0.0-2-g56ba60c` |
| Size | 16,384 bytes (initial SP `0x2000DFE0`, reset vector `0x0000054D`) |
| SHA-256 | `038dd8e6cd4a6175b79137b111398d0640eb9e63b2facfcb7e12b698e09aa7cf` |

Script 2 offers it when run without `-i` and `bootloader_backup.bin` is missing. To use it
directly: `python erase-chip_program-bootloader_set-bootprot.py -i firmware/bootloader-microchip_pykit_explorer-v4.0.0-2-g56ba60c.bin`.
It is the only `.bin` file not ignored by `.gitignore`, so students' own backups stay out of git.

## Options common to scripts 1 and 2

| Option | Meaning |
|---|---|
| `--probe UID` | Debug probe to use (unique ID or part of it, from `python -m pyocd list` run with `.venv`'s Python, e.g. `BUR212681170`). Only needed when more than one probe is connected |
| `-f`, `--frequency FREQ` | SWD clock, e.g. `500k`, `1M` (default), `4M` |
| `-y`, `--yes` | Don't ask for confirmation (for automation) |
| `-v`, `--verbose` | Show pyOCD log messages and full tracebacks (`-vv` for debug) |
| `--no-snap-switch` | Don't touch the Snap's firmware. It must already run CMSIS-DAP v2 firmware and is left that way. Use this if you program with pyOCD rather than MPLAB tools |
| `--allow-unpatched-pyocd` | Continue even if the [Snap packet-size workaround](#mplab-snap-packet-size-workaround) can't be installed in this pyOCD version. For experts only: the Snap may hang on large reads |

Exit code: `0` = success, `1` = error or aborted, `2` = bad command-line arguments, `130` = Ctrl-C.

## Typical use

```bash
# Save the bootloader and fuses, then wipe the chip (Snap ends on MPLAB firmware)
python remove-bootloader_clear-bootprot_erase-chip.py

# ... build, program and debug your C/C++ code from MPLAB for VS Code or MPLAB X ...

# Put the bootloader back and protect it
python erase-chip_program-bootloader_set-bootprot.py

# Install CircuitPython through the bootloader's PYKITBOOT drive
python copy-uf2_to_pykitboot.py

# ...or do the last two steps in one go
python erase-chip_program-bootloader_set-bootprot.py --copy-uf2
```

---

## Notes

### The Snap's two firmwares
The Snap runs one of two application firmwares, and the tools can't share them:

| Firmware | Used by | `python -m pyocd list` |
| --- | --- | --- |
| MPLAB (Microchip protocol) | MPLAB for VS Code, MPLAB X, MPLAB IPE | not listed |
| CMSIS-DAP v2 | pyOCD, and so scripts 1 and 2 | `Snap CMSIS-DAP` |

`snap_firmware.py` reads the Snap's USB product ID to find which firmware it's running. It only
calls pycmsisdapswitcher when a switch is actually needed, so a Snap already in the right mode is
never reflashed. Each switch takes about 20-25 s, so scripts 1 and 2 take up to about 50 s longer
than the chip work alone. Don't unplug the Snap during a switch.

Ctrl-C is the one case where the Snap is **not** switched back: a second Ctrl-C during the
switch could leave it half-programmed. The script prints the command to run instead, with the
full path to `.venv`'s Python: `python -m pycmsisdapswitcher --fwtype mplab`.

With `--copy-uf2` the Snap is switched back only after CircuitPython has been copied and
confirmed running, so it isn't reflashed while the board's bootloader is waiting for the file.

### BOOTPROT and the User Page
The SAME51 "fuses" are the first words of the 512-byte NVM User Page at `0x00804000`
(from the Microchip SAME51_DFP pack, `ATSAME51J20A.atdf`):

| Word | Bits | Field |
|---|---|---|
| 0 (`0x00804000`) | 29:26 | `NVMCTRL_BOOTPROT`: protected size = (15 − value) × 8 KB. `0xF` = 0 KB, `0xD` = 16 KB |
| 2 (`0x00804008`) | 31:0 | `NVMCTRL_REGION_LOCKS`: 1 bit per 32 KB region, 1 = unlocked |

The page is always erased and rewritten as a whole, so the scripts always read the page, change
only the bits above, and write all 512 bytes back. New fuse values take effect after a reset. The
scripts reset the chip and then read NVMCTRL `STATUS` (`0x41004012`) and `RUNLOCK`
(`0x41004018`) to confirm the new values are in effect.

### How the User Page is written
The scripts don't use the pack's `ATSAME51_USER_ROW.FLM` flash algorithm (the one `pyocd flash`
would use for `0x00804000`). In testing with pyOCD 0.44.1 its erase reported success but left the
page unchanged. Writes that only clear bits (e.g. BOOTPROT 0xF → 0xD) still worked, but setting
bits back (0xD → 0xF) silently failed. The scripts instead drive NVMCTRL directly over SWD:

1. `EP` (erase page), then check the page reads all `0xFF`. If it doesn't, stop without writing.
2. `PBC` (clear the page buffer).
3. For each 16 bytes: load the page buffer, then `WQW` (write quad word). `WP` (write page)
   isn't supported for the user page.
4. Read the whole page back and compare.

After each command the NVMCTRL error flags (`ADDRE`, `PROGE`, `LOCKE`, `NVME`) are checked.

### Don't use `pyocd erase --chip` on this device
pyOCD's chip erase erases **every** flash region it knows about, and for this pack that includes
the User Page. It would reset all fuses, including reserved factory bits, to `0xFF`. The scripts
erase only the 1 MB main flash.

### MPLAB Snap packet-size workaround
With pyOCD 0.44.1 the Snap (CMSIS-DAP v2 firmware) fails on any read of about 1 KB or more: pyOCD
gets an empty response (`IndexError: bytearray index out of range`) and the Snap may stop
responding until it is unplugged. The Snap reports a 512-byte packet size, and two full-size
512-byte responses in a row trigger the failure. `same51_nvm.py` makes pyOCD use 508-byte
packets instead, which avoids it. This only affects the scripts while they run, not your pyOCD
install.

The workaround patches pyOCD internals, which is why `requirements.txt` limits pyOCD to the
tested `0.44.x` series. If the patch can't be installed, for example with an untested pyOCD,
scripts 1 and 2 **stop before touching the Snap or the board**, explain why, and tell you to run
the installer. They also check, right after connecting, that pyOCD really read the packet size
through the patch. `--allow-unpatched-pyocd` overrides both checks.

To try a newer pyOCD, raise the limit in `requirements.txt`, run the installer, and test reads
of 1 KB or more on hardware before relying on it.

**The plain `pyocd` command line does not have this workaround**, so large `pyocd savemem` /
`pyocd flash` operations with the Snap may fail the same way.

### Restoring the original fuses by hand
`bootloader_backup.userpage.bin` holds the User Page as it was before script 1 changed it.
Don't use `pyocd flash` to write it back: that uses the `USER_ROW.FLM` algorithm described
above, which can't set bits back to 1. Use the scripts' own routine instead. It talks to pyOCD
directly, so first put the Snap on CMSIS-DAP firmware (`python -m pycmsisdapswitcher --target snap`),
and afterwards back on MPLAB firmware (`python -m pycmsisdapswitcher --fwtype mplab`). Here
`python` must be `.venv`'s Python (`.venv\Scripts\python` on Windows, `.venv/bin/python` on
macOS/Linux):
```bash
python -c "import argparse,same51_nvm as n; n.configure_logging(0); s=n.open_session(argparse.Namespace(probe=None,frequency='1M')); s.open(); n.write_user_page(s, open('bootloader_backup.userpage.bin','rb').read()); s.target.reset(); s.close()"
```
Run it from this folder. Never write a User Page image that wasn't read from this same chip.

---

## Troubleshooting

| Message | Cause / fix |
|---|---|
| `the tools are not installed yet (no '.venv' folder)` | Run `.\install_pykit_tools.bat` (Windows) or `./install_pykit_tools.sh` (macOS/Linux) once |
| `<package> <version> is installed; these scripts need ...` / `... is not installed` | `.venv` has the wrong version. Run the installer again; if that doesn't help, run it with `--clean` |
| `Python 3.x is running ...; these scripts need Python 3.10 or newer` | `.venv` was built with an old Python. Run the installer with `--clean` |
| `the MPLAB Snap packet-size workaround could not be installed` | An untested pyOCD version is in `.venv`. Run the installer again (see [MPLAB Snap packet-size workaround](#mplab-snap-packet-size-workaround)) |
| `Python 3.12 was installed but cannot be found yet` (Windows installer) | Open a new command prompt and run `.\install_pykit_tools.bat` again |
| `no MPLAB Snap found on USB` | The Snap isn't connected, or it's in AVR mode (see [Other requirements](#other-requirements)) |
| `N MPLAB Snaps are connected` | Unplug all Snaps but one |
| `the Snap is in its bootloader (recovery) mode` | Run `python -m pycmsisdapswitcher --action recover --target snap` (with `.venv`'s Python; the error message shows the full command) |
| `switching the Snap to ... firmware failed` | Usually no internet on the first switch (firmware not cached yet), or a USB glitch. Replug the Snap and run again |
| `the target operations above succeeded, but ...` | The chip work is done; only the switch back failed. Run the `python -m pycmsisdapswitcher --fwtype mplab` command shown in the message |
| MPLAB for VS Code after a script: `Transmission on endpoint 2 failed (err = -10121)` / `Connection Failed` | The Snap has a different MPLAB firmware version from the one MPLAB expects (e.g. MPLAB installed a newer Snap pack after the script ran). Unplug and replug the Snap's USB cable, then program again: MPLAB updates the Snap's firmware itself |
| `no debug probe found` | With `--no-snap-switch`: the Snap doesn't have CMSIS-DAP firmware (check with `.venv`'s `python -m pyocd list`) |
| `more than one debug probe is connected` | Add `--probe <UID>` |
| `SWD/JTAG communication failure (No ACK)` | Target not powered, SWD cable not connected or wired wrongly, or a terminal is open on the Snap's COM port. Try `-f 500k` |
| `ERROR (unexpected) ... USB / debug-probe communication failure` | Unplug and replug the Snap's USB cable, then run the script again |
| `NVMCTRL reports BOOTPROT=... has not taken effect` | Power-cycle the target board and run the script again |
| `blank check FAILED` / `verify FAILED` | Run again. If it keeps failing, use a lower `-f` and check the wiring |
| Lines like `Error probing AP#2 ... FAULT ACK` (only with `-v`) | Harmless: pyOCD checks for debug ports the SAME51 doesn't have |
| `no PYKITBOOT drive with Board-ID ... found` | Connect the board's own USB port (not the Snap's) and double-tap RESET. A drive with the wrong Board-ID belongs to another board and is listed as `ignoring ...` |
| `timed out ... waiting for PYKITBOOT to disappear` | The bootloader didn't accept the file. Check the board, then run the tool again |
| `timed out ... waiting for a new CIRCUITPY drive` | CircuitPython didn't start or mount. Try a longer `--timeout` |
| `boot_out.txt version does not match the UF2` | The board is running a different CircuitPython build than `firmware/firmware.uf2` |
