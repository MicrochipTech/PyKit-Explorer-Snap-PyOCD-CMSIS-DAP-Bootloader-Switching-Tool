#!/usr/bin/env python3
"""Erase the ATSAME51J20A, program a saved 16 KB bootloader and set BOOTPROT to 16 KB.

Steps:
  0. Switch the MPLAB Snap to CMSIS-DAP v2 firmware for pyOCD (skipped if it already runs it).
  1. Check the bootloader file is exactly 16384 bytes with a sane stack pointer / reset vector.
  2. Set BOOTPROT=0xF and unlock all NVM regions (preserving all other fuse bits) so the whole
     flash can be erased, then reset and confirm NVMCTRL reports the new values.
  3. Erase all 1 MB of main flash and blank-check it.
  4. Program the bootloader at 0x00000000 and verify it by reading it back.
  5. Set BOOTPROT=0xD (16 KB protected) in the user page and verify it.
  6. Reset the target and let it run; confirm NVMCTRL reports BOOTPROT=0xD.
  7. Only with --copy-uf2: wait for the PYKITBOOT drive, copy firmware/firmware.uf2 to it and
     check CircuitPython starts with that build (see copy-uf2_to_pykitboot.py). The UF2 file is
     checked before anything on the chip is changed.
  8. Switch the Snap back to MPLAB firmware (also done if a step fails or the prompt is
     answered "no"; skip both switches with --no-snap-switch). With --copy-uf2 this happens
     after the copy, so the Snap is not reflashed while the board's bootloader is waiting.

The bootloader file is normally the one saved by remove-bootloader_clear-bootprot_erase-chip.py.
If -i is not given and bootloader_backup.bin is missing, the script offers to use the factory
bootloader kept in firmware/ (FACTORY_BOOTLOADER below) instead.
"""

import argparse
import struct
from pathlib import Path

import env_check

env_check.ensure_ready()  # re-run with .venv's Python and check package versions first

import pykitboot_uf2 as uf2tool  # noqa: E402  (imports below need pyOCD: only after the check)
import same51_nvm as nvm  # noqa: E402
import snap_firmware as snap  # noqa: E402
from same51_nvm import ScriptError, info, step  # noqa: E402

COPY_UF2_WAIT_S = 30.0          # --copy-uf2: how long to wait for PYKITBOOT after the reset

# PyKit Explorer factory bootloader (UF2 bootloader v4.0.0-2-g56ba60c, identical to a backup read
# from a board). Offered when no -i is given and the student's bootloader_backup.bin is missing.
FACTORY_BOOTLOADER = (Path(__file__).resolve().parent / "firmware"
                      / "bootloader-microchip_pykit_explorer-v4.0.0-2-g56ba60c.bin")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Erase the ATSAME51J20A 1 MB main flash, program a 16 KB bootloader at "
                    "0x00000000 and set the BOOTPROT fuse to protect 16 KB.")
    parser.add_argument("-i", "--input", metavar="PATH", default=None,
                        help=f"bootloader .bin file to program (default: {nvm.DEFAULT_BOOTLOADER_FILE}; "
                             "if that is missing, offers the factory bootloader in "
                             f"{FACTORY_BOOTLOADER.parent.name}/{FACTORY_BOOTLOADER.name}). "
                             f"Must be exactly {nvm.BOOTLOADER_SIZE} bytes.")
    parser.add_argument("--copy-uf2", action="store_true",
                        help=f"afterwards, copy {uf2tool.UF2_PATH.parent.name}/{uf2tool.UF2_PATH.name} "
                             f"to the {uf2tool.BOOT_LABEL} drive and check CircuitPython starts "
                             "(same as running copy-uf2_to_pykitboot.py; waits up to "
                             f"{COPY_UF2_WAIT_S:g} s for {uf2tool.BOOT_LABEL} to appear)")
    nvm.add_common_arguments(parser)
    snap.add_arguments(parser)
    return parser.parse_args()


def choose_bootloader_file(args: argparse.Namespace) -> Path:
    """The -i file if given; else bootloader_backup.bin; else (after asking) the factory copy."""
    if args.input is not None:
        bl_path = Path(args.input)
        if not bl_path.is_file():
            raise ScriptError(f"bootloader file '{bl_path}' not found")
        return bl_path

    bl_path = Path(nvm.DEFAULT_BOOTLOADER_FILE)
    if bl_path.is_file():
        return bl_path
    if not FACTORY_BOOTLOADER.is_file():
        raise ScriptError(f"bootloader file '{bl_path}' not found (and the factory copy "
                          f"{FACTORY_BOOTLOADER} is missing too)")
    info(f"'{bl_path}' (your backup from Task A) was not found in {Path.cwd()}")
    info(f"this folder has a copy of the PyKit Explorer factory bootloader: "
         f"{FACTORY_BOOTLOADER.parent.name}/{FACTORY_BOOTLOADER.name}")
    nvm.confirm("Use the factory bootloader instead? (Answer no if you have your own backup: "
                f"put it back here as {nvm.DEFAULT_BOOTLOADER_FILE} and run again.)", args.yes)
    return FACTORY_BOOTLOADER


def main() -> None:
    args = parse_args()
    nvm.configure_logging(args.verbose)
    nvm.require_packet_workaround(args)

    step("Checking bootloader file")
    bl_path = choose_bootloader_file(args)
    bootloader = bl_path.read_bytes()
    info(f"file: {bl_path.resolve()} ({len(bootloader)} bytes)")
    if len(bootloader) != nvm.BOOTLOADER_SIZE:
        raise ScriptError(f"'{bl_path}' is {len(bootloader)} bytes; it must be exactly "
                          f"{nvm.BOOTLOADER_SIZE} bytes (16 KB). Nothing was changed.")
    problems = nvm.vector_table_problems(bootloader)
    if problems:
        for p in problems:
            info(f"problem: {p}")
        raise ScriptError(f"'{bl_path}' does not look like a valid bootloader image. "
                          "Nothing was changed.")
    sp, rv = struct.unpack_from("<II", bootloader, 0)
    info(f"vector table OK: initial SP=0x{sp:08X}, reset vector=0x{rv:08X}")

    uf2 = None
    if args.copy_uf2:
        step("Checking UF2 file (--copy-uf2)")
        try:
            uf2 = uf2tool.load_uf2(uf2tool.UF2_PATH)
        except uf2tool.UF2Error as e:
            raise ScriptError(f"{e}. Nothing was changed.") from None
        uf2tool.describe_uf2(uf2)

    with snap.cmsis_dap_firmware(args):
        step("Connecting")
        session = nvm.open_session(args)
        with session:
            nvm.require_packet_workaround_applied(args)
            step("Reading fuses (NVM User Page)")
            nvm.describe_user_page(nvm.read_user_page(session))

            nvm.confirm("ERASE all 1 MB of flash, program the bootloader and set BOOTPROT to 16 KB"
                        + (f", then copy {uf2.path.name} to {uf2tool.BOOT_LABEL}" if uf2 else "") + "?",
                        args.yes)

            step("Clearing BOOTPROT and region locks so the whole flash can be erased")
            nvm.clear_protection(session)

            step("Erasing chip")
            nvm.erase_main_flash_and_verify(session)

            step(f"Programming bootloader at 0x{nvm.BOOTLOADER_ADDR:08X}")
            nvm.program_and_verify(session, nvm.BOOTLOADER_ADDR, bootloader)

            step(f"Setting BOOTPROT=0x{nvm.BOOTPROT_16KB:X} ({nvm.bootprot_kb(nvm.BOOTPROT_16KB)} KB)")
            page = nvm.read_user_page(session)
            nvm.write_user_page(session, nvm.modified_user_page(page, nvm.BOOTPROT_16KB, unlock_all=False))
            nvm.describe_user_page(nvm.read_user_page(session))

            step("Resetting target and letting it run")
            session.target.reset()
            nvm.check_effective_protection(session, nvm.BOOTPROT_16KB, None)

        if uf2:
            # The debug session is closed and the target is running the bootloader, which stays in
            # UF2 mode because the application area is erased.
            try:
                uf2tool.copy_and_verify(uf2, drive=None, timeout_s=uf2tool.DEFAULT_TIMEOUT_S,
                                        assume_yes=True, wait_for_drive_s=COPY_UF2_WAIT_S)
            except uf2tool.UF2Error as e:
                raise ScriptError(f"bootloader restore succeeded, but the UF2 copy failed: {e}\n"
                                  "    Run copy-uf2_to_pykitboot.py to retry the copy.") from None

    step("Done")
    info(f"bootloader from {bl_path} programmed and verified; BOOTPROT=0xD (16 KB) in effect; "
         "target running.")
    if uf2:
        info(f"CircuitPython running: {uf2.version_line}")
    if not args.no_snap_switch:
        info("Snap is back on MPLAB firmware.")


if __name__ == "__main__":
    nvm.run(main)
