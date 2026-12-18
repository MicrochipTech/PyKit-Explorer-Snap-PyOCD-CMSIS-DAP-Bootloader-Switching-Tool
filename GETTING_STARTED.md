# Getting Started: a step-by-step guide for first-time users

This guide assumes you have never done any of this before. Follow it from top to bottom and
don't skip steps. You don't need to understand everything as you go; each step tells you
exactly what to type and what you should see.

If something goes wrong, stop and look at [When something goes wrong](#10-when-something-goes-wrong).
**Don't unplug anything in the middle of a step.**

---

## Contents

1. [What is this, and why would I use it?](#1-what-is-this-and-why-would-i-use-it)
2. [Why remove the bootloader?](#2-why-remove-the-bootloader)
3. [Words you will see](#3-words-you-will-see)
4. [What you need](#4-what-you-need)
5. [One-time setup: get the files](#5-one-time-setup-get-the-files)
6. [One-time setup: open a terminal in the folder](#6-one-time-setup-open-a-terminal-in-the-folder)
7. [One-time setup: run the installer](#7-one-time-setup-run-the-installer)
8. [Connect the hardware](#8-connect-the-hardware)
9. [Using the tools](#9-using-the-tools)
   - [Task A: wipe the board so you can program it in C/C++](#task-a-wipe-the-board-so-you-can-program-it-in-cc)
   - [Task B: put CircuitPython back](#task-b-put-circuitpython-back)
10. [When something goes wrong](#10-when-something-goes-wrong)
11. [The golden rules](#11-the-golden-rules)

---

## 1. What is this, and why would I use it?

Your **PyKit Explorer board** comes with **CircuitPython** on it. CircuitPython lets you program
the board in Python by saving files to a USB drive called **CIRCUITPY**.

Sometimes you want to program the board in **C/C++** instead, using Microchip's tools (MPLAB X or
MPLAB for VS Code). This guide does that by wiping the chip first ([section 2](#2-why-remove-the-bootloader)
explains why). The catch: the chip also holds a small, special program called the
**bootloader**, and it is protected. If you wipe it without saving it first, you can't easily get
CircuitPython back.

These tools do the dangerous parts safely:

- **Task A** saves the bootloader to a file on your computer, removes the protection, and wipes
  the chip. The board is then ready for your C/C++ code.
- **Task B** puts the saved bootloader back, protects it again, and reinstalls CircuitPython.
  The board is then back to how it came.

You type commands into a **terminal** (a text window) to run the tools. This guide shows you how.

---

## 2. Why remove the bootloader?

**Removing the bootloader isn't the only way to program the PyKit Explorer in C/C++.** This
section explains the other way, and why this guide doesn't use it. You don't need any of this to
follow the guide. If you just want to get started, skip ahead to [section 3](#3-words-you-will-see).

### How the chip's memory is laid out

The chip's program memory (called **flash**) is 1 MB. As the board comes from the factory, it is
split into two parts:

| Address range                   | Size             | What's there                                               |
| ------------------------------- | ---------------- | ---------------------------------------------------------- |
| `0x00000000` - `0x00003FFF` | 16 KB            | The **bootloader** (protected by **BOOTPROT**) |
| `0x00004000` - `0x000FFFFF` | 1 MB minus 16 KB | **CircuitPython** (or any other program)             |

An **address** is a number that says where something is in memory. Numbers starting with `0x`
are written in **hexadecimal** (base 16), the usual way of writing addresses.

The very start of memory, address `0x00000000`, is special. It holds the **reset vector**:
the information that tells the chip where to start running a program after it is powered on or
reset. Whatever program sits at the start of memory always runs first.

### The other way: keep the bootloader

With the bootloader left in place, it stays at the start of memory and always runs first. After
every reset, it checks for a program at `0x00004000` and starts it. (A double-tap on RESET
makes it show the PYKITBOOT drive instead.) That's how CircuitPython is started today, and it
can start your own C/C++ program in exactly the same way.

In outline, an experienced user would:

1. Set up the C/C++ project so the program is built to start at `0x00004000`, just after the
   16 KB bootloader, instead of at `0x00000000`. This is done in the project's **linker**
   settings (the linker is the build step that decides where each part of the program goes in
   memory).
2. Load the program onto the board in one of two ways:
   - **As a UF2 file:** convert the built program into a UF2 file (with a converter tool such as
     Microsoft's `uf2conv.py`) and copy it to the PYKITBOOT drive, the same way CircuitPython is
     installed. No Snap is needed.
   - **With the Snap:** program and debug it from MPLAB X or MPLAB for VS Code, writing only from
     `0x00004000` onwards and leaving the bootloader alone.

Because the bootloader is never removed, nothing needs to be backed up or restored. Getting
CircuitPython back is just a matter of copying its UF2 file to PYKITBOOT again.

### Why this guide removes the bootloader instead

The keep-the-bootloader method works, but it gives a beginner several new ways to get stuck:

- **The start address must be right.** New projects in MPLAB, and most tutorials and examples,
  build programs to start at `0x00000000`. If you forget to move the program to `0x00004000`,
  or set the address wrong, your program won't run or won't load, and it isn't obvious why.
- **The bootloader has already changed the chip's settings.** Before it starts your program, the
  bootloader sets up the chip's clocks and USB for its own use, and your program inherits that
  set-up. Datasheet and tutorial examples assume the chip is in its power-on state, so code that
  works on a blank chip may behave differently here.
- **Debugging is more confusing.** After every reset, the bootloader runs before your program,
  so what the debugger shows at reset is code you didn't write.

Removing the bootloader avoids all three. Your program sits at the start of memory, at the reset
vector, and starts on a chip in its power-on state. That matches the way MPLAB sets up new
projects and the way the datasheet and most examples are written. Because Task A saves a backup
of the bootloader first, Task B can always put the board back to how it came.

### Should I try the other way?

It's a perfectly good method once you're comfortable programming the board in C/C++, but this
guide doesn't cover it. If you do try it, **don't run Task A**, because that method needs the
bootloader to stay on the chip. If you've already run Task A, run Task B first to put the
bootloader back.

---

## 3. Words you will see

You don't need to memorise these. Come back here if a word confuses you.

| Word                                                                                                      | What it means                                                                                                                  |
| --------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------ |
| **Board** / **target**                                                                        | Your PyKit Explorer board, the thing being programmed                                                                          |
| **Chip** / **MCU**                                                                            | The main black chip on the board. Its name is **ATSAME51J20A**                                                           |
| [**MPLAB Snap**](https://www.microchip.com/en-us/development-tool/pg164100) (or just **Snap**) | The small programmer that connects your computer to the board's programming pins                                               |
| **Firmware**                                                                                        | The software that runs *inside* a device. The board has firmware, and so does the Snap                                       |
| **Bootloader**                                                                                      | A small program at the very start of the chip's memory. It creates the **PYKITBOOT** drive used to install CircuitPython |
| **BOOTPROT**                                                                                        | A setting inside the chip that protects the bootloader from being erased                                                       |
| **CircuitPython**                                                                                   | The Python system that normally runs on the board                                                                              |
| **UF2 file**                                                                                        | A file that installs firmware when you copy it onto the board's PYKITBOOT drive                                                |
| **PYKITBOOT**                                                                                       | A USB drive that appears on your computer when the board's bootloader is running                                               |
| **CIRCUITPY**                                                                                       | A USB drive that appears on your computer when CircuitPython is running                                                        |
| **SWD**                                                                                             | The two-wire connection the Snap uses to program the chip                                                                      |
| **Terminal**                                                                                        | A window where you type commands instead of clicking. On Windows it's called **Command Prompt**                          |
| **Command**                                                                                         | A line of text you type into the terminal, then press **Enter** to run                                                   |
| **Folder** / **directory**                                                                    | The same thing: a folder of files                                                                                              |
| **Python**                                                                                          | The programming language these tools are written in. The installer sets it up for you                                          |

### About the Snap's two "modes"

The Snap can run one of two firmwares. Only one can be on it at a time:

| Snap firmware                | Who needs it                                                |
| ---------------------------- | ----------------------------------------------------------- |
| **MPLAB firmware**     | MPLAB X and MPLAB for VS Code (for writing your C/C++ code) |
| **CMSIS-DAP firmware** | These tools                                                 |

**You don't have to do anything about this.** The tools check which firmware your Snap has,
change it if needed, and change it back to MPLAB firmware when they finish. Each change takes
about 20-25 seconds, and the Snap's lights may flash. That's normal.

---

## 4. What you need

Tick these off before you start:

- [ ] A computer running **Windows 10 or 11** (macOS and Linux also work; see the notes in each step)
- [ ] An **internet connection** (needed for setup, and the first time you use the Snap on this computer)
- [ ] A **PyKit Explorer board** (EV34F34A)
- [ ] An [**MPLAB Snap** programmer](https://www.microchip.com/en-us/development-tool/pg164100)
  (or another programmer: see [Using a different programmer](#using-a-different-programmer) below)
- [ ] A [**Debugger Adapter** Board](https://www.microchip.com/en-us/development-tool/ac102015) to connect between the Snap programmer and the PyKit Explorer's **J10** programming header
- [ ] A **USB cable for the Snap** (micro-USB)
- [ ] A **USB-C cable for the PyKit Explorer board**. It must be a **data** cable, not a charge-only cable. If
  you're unsure, use the one that came with the board
- [ ] About **20 minutes** for the first-time setup

### Using a different programmer

The same job can be done with other suitable programmers, such as an **Atmel-ICE**,
**PICkit 5** or **PICkit Basic**. However, **this guide and these tools only cover the MPLAB
Snap.** Other programmers aren't supported, and you'll need to work out the details yourself
from that programmer's own documentation. For example: how to wire it to the board's **J10**
header, and which firmware it needs to run.

The tools look for a Snap when they start. If they can't find one, they stop with
`no MPLAB Snap found on USB` before anything on the board is changed. If you're new to this,
use the Snap.

---

## 5. One-time setup: get the files

You only do this once on each computer.

1. Open this web page in your browser:
   **https://github.com/MicrochipTech/PyKit-Explorer-Snap-PyOCD-CMSIS-DAP-Bootloader-Switching-Tool**
2. Click the green **`<> Code`** button, then click **Download ZIP**.
3. Open your **Downloads** folder. Find the ZIP file you just downloaded.
4. **Windows:** extract the ZIP file to **`C:\PyKit`**:

   1. **Right-click** the ZIP file and choose **Extract All...**
   2. A window opens with a box labelled *"Files will be extracted to this folder"*. Click in
      that box, delete everything in it, and type `C:\PyKit`
   3. Click **Extract**.

   **Mac:** double-click the ZIP file, then move the new folder somewhere easy to find, for
   example your **Documents** folder.

   **Linux:** extract it to a folder in your home folder.

> **⚠ Windows: use a short folder like `C:\PyKit`. Don't leave it in Downloads or Documents.**
> Windows can't handle file paths longer than 260 characters, and the installer creates some
> files with very long paths deep inside the folder. If the folder's own path is too long, the
> installer stops with *"the project folder's path is too long for Windows"*. Also avoid
> **OneDrive** folders: they make the path longer and try to sync thousands of files.
>
> If Windows won't let you create `C:\PyKit` (some school or work computers don't allow it),
> use `C:\Users\your_name\PyKit` instead, where `your_name` is your Windows user name.

> **Important:** don't run the tools from inside the ZIP file without extracting it, and don't
> move single files out of the folder. All the files must stay together in the same folder.

Inside `C:\PyKit` you'll find one folder, called
`PyKit-Explorer-Snap-PyOCD-CMSIS-DAP-Bootloader-Switching-Tool-main`. **That** is the folder this
guide calls **"the project folder"**. Inside it you should see files like
`install_pykit_tools.bat`, `README.md` and a folder called `firmware`.

---

## 6. One-time setup: open a terminal in the folder

You type every command in this guide into a terminal that is **open in the project folder**.
You'll do this step again every time you come back to use the tools.

### Windows

1. Open the project folder in **File Explorer** (the normal yellow-folder window).
2. Click once in the **address bar** at the top of the window (where the folder's path is shown).
   The text turns blue.
3. Type `cmd` and press **Enter**.
4. A black window opens. This is **Command Prompt**, and it is already "in" the project folder.
   The last line ends with the folder's name and a `>`, for example:

   ```
   C:\PyKit\PyKit-Explorer-Snap-PyOCD-CMSIS-DAP-Bootloader-Switching-Tool-main>
   ```

   The blinking cursor after the `>` is where you type.

### macOS

1. Open the **Terminal** app (press **Cmd + Space**, type `Terminal`, press **Enter**).
2. Type `cd ` (the letters c, d, then a **space**). Don't press Enter yet.
3. Drag the project folder from Finder and drop it onto the Terminal window. Its path appears.
4. Press **Enter**.

### Linux

Open the project folder in your file manager, right-click an empty area and choose
**Open in Terminal**.

### Tips for typing commands

- Type commands **exactly** as shown, including dots, slashes and dashes.
- Press **Enter** after each command to run it.
- **To paste** into the terminal: right-click in the window (Windows), or press
  **Ctrl + Shift + V** (Linux) or **Cmd + V** (macOS).
- **Long file names:** type the first few letters and press the **Tab** key. The terminal
  finishes the name for you.
- To **stop** a command that is waiting for you, close the window. Avoid pressing **Ctrl + C**
  while a tool is running (see [the golden rules](#11-the-golden-rules)).

---

## 7. One-time setup: run the installer

The installer sets up everything the tools need (Python and some add-ons). It only changes
things inside the project folder and, if needed, installs Python for your user account. It
doesn't need administrator rights on Windows.

1. Make sure you're connected to the internet.
2. In the terminal from step 6, type this and press **Enter**:

   | Your computer | Type this                       |
   | ------------- | ------------------------------- |
   | Windows       | `.\install_pykit_tools.bat`   |
   | macOS / Linux | `bash install_pykit_tools.sh` |

   On Windows, type the dot and backslash (`.\`) at the start. They make sure the installer in
   **this** folder runs, not some other file with a similar name.
3. **If it asks a question**, read it and answer:

   - *"Install Python 3.12 now ...? [Y/N]"*: press **Y**. (Only asked if Python isn't installed.)
   - *(Linux only)* It may ask for your password, and whether to install "udev rules". Answer
     **yes**. These let the tools talk to the Snap.
4. Wait. This can take **2-10 minutes**. Lots of text will scroll past; that's normal.
5. **When it worked**, the last lines look like this:

   ```
   ==> Done. Run the scripts from this folder, for example:
   ```

   You can now carry on to [step 8](#8-connect-the-hardware).

**If it didn't work**, the last lines start with `ERROR:`. Read the message; it usually tells
you what to do. The most common ones:

| You see                                                           | Do this                                                                                                                                                                    |
| ----------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `Python 3.12 was installed but cannot be found yet`             | Close the terminal, open a new one (step 6) and run the installer again                                                                                                    |
| `the project folder's path is too long for Windows`             | Move the project folder to `C:\PyKit` (see [step 5](#5-one-time-setup-get-the-files)), open a new terminal there (step 6), then run `.\install_pykit_tools.bat --clean` |
| `No such file or directory` near the end of the installing step | Same as above: the folder's path is too long. Move it to `C:\PyKit` and run `.\install_pykit_tools.bat --clean` there                                                  |
| Anything about the **internet connection**                  | Check you're online, then run the installer again                                                                                                                          |
| `The installation check failed`                                 | Run it again with `--clean` at the end: `.\install_pykit_tools.bat --clean`                                                                                            |

Running the installer again is always safe.

---

## 8. Connect the hardware

### 8.1 Before you plug anything in

Close these programs if they are open. They can "hold on to" the Snap and stop the tools from
using it:

- MPLAB X IDE
- MPLAB IPE
- VS Code (if you use MPLAB for VS Code)
- Any serial terminal or serial monitor (VS Code Serial Monitor, PuTTY, Tera Term, Arduino Serial Monitor, Mu, Thonny, ...)

### 8.2 Connect the Snap to the board

The board's programming header is labelled **J10**. It's a small connector with 10 pins in
two rows close to the pin labeled 3V3. Because
the connectors on the Snap programmer and J10 are different sizes, you need to use an adapter\.

This guide assumes you will use the [ICD5 / PICKit5 Target Adapter board](www.microchip.com/en-us/development-tool/ac102015) to connect between the Snap Programmer and the PyKit Explorer target board. Connect the 10-pin ribbon cable to the AVR/JTAG port on the ICD5 / PICKit5 Target Adapter board and connect the other end to the SWD connector (J10) on the PyKit Explorer

**Wire them like this.** Pins not listed are left unconnected.[v]()

| Signal               | Snap pin                  | Board J10 pin           |
| -------------------- | ------------------------- | ----------------------- |
| RESET                | **1** (▲ triangle) | **10**            |
| Target voltage (VTG) | **2**               | **1**             |
| Ground (GND)         | **3**               | **3** (or 5 or 9) |
| SWCLK (clock)        | **5**               | **4**             |
| SWDIO (data)         | **8**               | **2**             |

> **Double-check your wiring before you power anything.** Wrong wiring is the most common
> reason the tools can't talk to the board. Pin 1 on J10 is usually marked with a small dot,
> a "1", or a square pad.

### 8.3 Plug in the USB cables

You need **two** USB cables:

1. **Board's USB-C port → your computer.** This cable powers the PyKit Explorer board. The Snap does **not** power the PyKit Explorer board, so this USB cable must always be plugged in. It's also how CircuitPython is copied onto the board in Task B.
2. **Snap's USB port → your computer.**

Only connect **one** Snap programmer at a time.

---

## 9. Using the tools

Every time you use the tools:

1. Open a terminal in the project folder ([step 6](#6-one-time-setup-open-a-terminal-in-the-folder)).
2. Connect the hardware ([step 8](#8-connect-the-hardware)).
3. Type the command for the task you want.

**How to read what the tools print:**

- Lines starting with `==>` are the steps being done, one after another.
- Indented lines underneath give details. You don't need to understand them.
- A line ending in **`[y/N]:`** is a question. Type **`y`** and press **Enter** to go ahead.
  Pressing just **Enter**, or typing anything else, cancels **safely** without changing the board.
- **`==> Done`** near the end means it worked.
- A line starting with **`ERROR:`** means it stopped. Read the message, then see
  [section 10](#10-when-something-goes-wrong).

**About typing `python`:** the commands below start with `.venv\Scripts\python` (Windows)
or `.venv/bin/python` (macOS/Linux). That's the copy of Python the installer set up inside the
project folder. Type it exactly as shown.

---

### Task A: wipe the board so you can program it in C/C++

**Do this once, before you program the board in C/C++ for the first time.** It saves the board's
bootloader to a file, removes the protection, and wipes the chip.

1. Type this command and press **Enter** (tip: type `rem` after `python ` and press **Tab**):

   | Your computer | Type this                                                               |
   | ------------- | ----------------------------------------------------------------------- |
   | Windows       | `.venv\Scripts\python remove-bootloader_clear-bootprot_erase-chip.py` |
   | macOS / Linux | `.venv/bin/python remove-bootloader_clear-bootprot_erase-chip.py`     |
2. **Wait.** First the tool switches the Snap to CMSIS-DAP firmware. This takes about 20-25
   seconds, and the very first time on a computer it also downloads that firmware. **Don't
   unplug anything.**
3. The tool reads the bootloader from the chip and shows some information about the chip's
   settings. Then it asks:

   ```
   Save the backups, then CLEAR BOOTPROT, UNLOCK all regions and ERASE all 1 MB of flash? [y/N]:
   ```

   Type **`y`** and press **Enter**.
4. **Wait** while it saves the backup files, removes the protection and erases the chip.
   At the end it switches the Snap back to MPLAB firmware (another 20-25 seconds).
5. **It worked** if you see:

   ```
   ==> Done
       bootloader saved to bootloader_backup.bin
       fuses saved to      bootloader_backup.userpage.bin
   ```

**Two new files are now in the project folder:**

- `bootloader_backup.bin`
- `bootloader_backup.userpage.bin`

> **⚠ These two files are very important. Don't delete, rename or move them.**
> You need `bootloader_backup.bin` to put CircuitPython back (Task B). Making a copy somewhere
> safe, such as a USB stick or cloud storage, is a good idea.

**What now?** The board is blank (the board's light won't do anything and no USB drive
appears; that's expected). The Snap is back on MPLAB firmware, so you can now open MPLAB X or
MPLAB for VS Code and program the board in C/C++.

---

### Task B: put CircuitPython back

**Do this when you've finished with C/C++ and want the board back to how it came.** It restores
the bootloader from your backup file, protects it again, and reinstalls CircuitPython.

You need `bootloader_backup.bin` in the project folder (made by Task A).

> **Lost your backup?** Run the command below anyway. When it can't find
> `bootloader_backup.bin`, it asks whether to use the **factory bootloader** that comes with these
> tools (in the `firmware` folder). Type **`y`** and press **Enter**, then carry on from step 4.
> If you *do* have your backup somewhere, type **`n`** instead, put it back in the project folder
> and run the command again.

1. Close MPLAB X / VS Code / IPE ([step 8.1](#81-before-you-plug-anything-in)).
2. Make sure **both** USB cables are plugged into the computer: the Snap's, **and** the board's
   USB-C (that's how CircuitPython is copied onto the board).
3. Type this command and press **Enter** (tip: type `era` after `python ` and press **Tab**,
   then type the ` --copy-uf2` at the end):

   | Your computer | Type this                                                                         |
   | ------------- | --------------------------------------------------------------------------------- |
   | Windows       | `.venv\Scripts\python erase-chip_program-bootloader_set-bootprot.py --copy-uf2` |
   | macOS / Linux | `.venv/bin/python erase-chip_program-bootloader_set-bootprot.py --copy-uf2`     |
4. **Wait** while the Snap switches to CMSIS-DAP firmware (20-25 seconds).
5. It asks:

   ```
   ERASE all 1 MB of flash, program the bootloader and set BOOTPROT to 16 KB, then copy firmware.uf2 to PYKITBOOT? [y/N]:
   ```

   Type **`y`** and press **Enter**.
6. **Wait.** This part takes a minute or two. You'll see these happen, in order:

   - The bootloader is written to the chip and protected.
   - A **PYKITBOOT** drive pops up on your computer.
   - CircuitPython is copied onto it. The PYKITBOOT drive disappears.
   - A **CIRCUITPY** drive pops up. CircuitPython is running again.
   - The Snap is switched back to MPLAB firmware.

   **Don't click on or open the drives while this is happening**, and don't unplug anything.
   If Windows shows a pop-up about a drive, you can ignore it or close it.
7. **It worked** if you see:

   ```
   ==> Done
       ...
       CircuitPython running: Adafruit CircuitPython ...
       Snap is back on MPLAB firmware.
   ```

Your board is back to normal and you can use it with CircuitPython again.

### Only need to reinstall CircuitPython?

If the bootloader is fine but CircuitPython is broken or missing, you don't need the Snap at all:

1. Plug the board's USB-C into the computer.
2. **Double-tap** the board's **RESET** button (press it twice quickly). A **PYKITBOOT** drive
   should appear. (If the chip is blank apart from the bootloader, PYKITBOOT appears by itself.)
3. Type:| Your computer | Type this                                         |
   | ------------- | ------------------------------------------------- |
   | Windows       | `.venv\Scripts\python copy-uf2_to_pykitboot.py` |
   | macOS / Linux | `.venv/bin/python copy-uf2_to_pykitboot.py`     |
4. Answer **`y`** to the question. It worked when a **CIRCUITPY** drive appears and the tool
   prints `==> Done`.

---

## 10. When something goes wrong

**First, don't panic.** The tools check everything before they change the board. If they stop
*before* the `[y/N]` question, or you answer "no", **nothing on the board was changed**.

**Then try these, in order:**

1. Read the `ERROR:` message. It usually says what's wrong and what to do.
2. Check both USB cables are plugged in, and the board's USB-C is plugged into the **computer**
   (not a phone charger).
3. Check the wiring between the Snap and J10 against [the table in step 8.2](#82-connect-the-snap-to-the-board).
4. Close MPLAB X, MPLAB IPE, VS Code and any serial terminal programs.
5. Unplug the Snap's USB cable, wait 5 seconds, plug it back in.
6. Run the same command again. Running a tool again is safe.

### Common messages

| Message (or part of it)                                                      | What it means                                                              | What to do                                                                                                                                                                                                    |
| ---------------------------------------------------------------------------- | -------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `the tools are not installed yet`                                          | The installer hasn't been run in this folder                               | Do [step 7](#7-one-time-setup-run-the-installer)                                                                                                                                                               |
| `'.venv\Scripts\python' is not recognized` / `No such file or directory` | The terminal isn't in the project folder, or the installer hasn't been run | Open the terminal the way [step 6](#6-one-time-setup-open-a-terminal-in-the-folder) shows, then try again. If it still fails, do step 7                                                                        |
| `... is installed; these scripts need ...`                                 | The setup is out of date                                                   | Run the installer again (step 7)                                                                                                                                                                              |
| `no MPLAB Snap found on USB`                                               | The computer can't see the Snap                                            | Check the Snap's USB cable. Try another USB port. If the Snap was ever used with *Microchip Studio*, ask your instructor                                                                                    |
| `MPLAB Snaps are connected; unplug all but one`                            | More than one Snap is plugged in                                           | Unplug the extra ones                                                                                                                                                                                         |
| `the Snap is in its bootloader (recovery) mode`                            | The Snap needs repairing                                                   | Copy the command shown in the message, paste it into the terminal and press Enter. Then run your task again                                                                                                   |
| `switching the Snap to ... firmware failed`                                | Usually no internet the first time, or a USB hiccup                        | Check the internet, unplug and replug the Snap, run again                                                                                                                                                     |
| `SWD/JTAG communication failure (No ACK)`                                  | The Snap can't talk to the chip                                            | The board isn't powered (check its USB-C), the wiring is wrong, or a serial terminal is open. Fix and run again                                                                                               |
| `already exists. Use --force to overwrite it` (Task A)                     | You already have backup files in the folder                                | **Stop and think.** If they are from *this* board and you just want to wipe again, the board is probably already wiped. Ask your instructor before using `--force`, because it replaces your backup |
| `the bootloader area does not look like a valid bootloader` (Task A)       | The chip is already blank (probably already wiped)                         | Nothing was changed. You can already program it in C/C++                                                                                                                                                      |
| `bootloader file 'bootloader_backup.bin' not found` (Task B)               | The backup file isn't in the project folder                                | Put your saved `bootloader_backup.bin` back in the project folder. If you lost it, see *Lost your backup?* in [Task B](#task-b-put-circuitpython-back)                                                      |
| `no PYKITBOOT drive ... found`                                             | The board's bootloader isn't showing its drive                             | Check the board's USB-C is plugged into the **computer**. Double-tap RESET and try again                                                                                                                |
| `timed out ... waiting for a new CIRCUITPY drive`                          | CircuitPython took too long to start                                       | Unplug the board's USB-C, plug it back in, and check whether CIRCUITPY appears                                                                                                                                |
| `the target operations above succeeded, but ...`                           | The board part worked; only putting the Snap back on MPLAB firmware failed | Copy the command shown in the message, paste it and press Enter                                                                                                                                               |
| `Interrupted - the target may be in a partially erased/programmed state`   | The tool was stopped part-way (Ctrl + C)                                   | Run the same command again from the start                                                                                                                                                                     |

If you're still stuck, take a **screenshot of the whole terminal window** and send it to your
instructor. The messages tell them exactly what happened.

---

## 11. The golden rules

1. **Never unplug the Snap or the board while a tool is running.** Wait for `==> Done` or `ERROR:`.
2. **Never delete `bootloader_backup.bin`.** Keep a copy somewhere safe.
3. **Don't press Ctrl + C while a tool is running.** If you have to stop it, run the same
   command again afterwards so the board isn't left half-finished.
4. **Close MPLAB X, MPLAB IPE, VS Code and serial terminals** before running a tool.
   Reopen them when it says `Done`.
5. **The board needs its own USB-C cable plugged in** to the computer. The Snap doesn't power it.
6. **Run everything from a terminal opened in the project folder.**
7. **If a question says `[y/N]` and you're not sure, press Enter.** That cancels safely.

---

*For the technical details behind these tools (options, what each step does to the chip,
and more troubleshooting), see [README.md](README.md).*
