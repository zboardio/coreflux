#!/usr/bin/env python3
"""kit_mock.py — a python-snap7 server holding the kit's DBs, running the algorithm of plc/health_kit.scl, started as
after a warm restart: the ring still holds a previous boot's slots. It proves the broker side, never the CPU.

The health loop is FC_PerfHealth's: Life moves on only when Echo confirms it, a value that is neither the current nor the
previous one counts BadEcho, and Age_s past LossLimit_s clears Healthy and counts a loss. A file STOP_FILE puts the mock
"into STOP": OB1 no longer runs, so Seq, Life and Age_s freeze while the DBs still answer reads. Create it
with `docker exec <mock> touch /tmp/kit-stop` and remove it to go back to RUN.

A power cycle (2026-11-22): with POWER_FILE present, the next gap of more than 3 s in the mock's own clock (`docker pause`
then `unpause`: the process stood still, as a CPU without power) is a power loss, and the mock comes back as after a
warm restart: OB884 keeps the boot that ended (DB_PerfDiag 24..35: date, time, last Seq), stamps a new boot, raises the
restart count and starts Seq at 1, while the ring keeps the old boot's slots, so its last records, written after the
reader's last read, are still there to be recovered.

The clock (DB_PerfHealth.Clock, layout 2) is stamped every cycle, as FC_PerfMon does. A file CLOCK_FILE holding a number
of seconds makes the mock's clock wrong by that much (positive = the PLC is behind), for every stamp it writes: the
records' and the clock's. `docker exec <mock> sh -c 'echo 2.5 > /tmp/kit-clock-offset'`; remove it to be right again.

The identity (2026-12-09) as the kit reads it after every start: until IDENTITY_DELAY_S after a start the CPU has not read
it yet (the S7-300's three SZL records zero, the S7-1500/S7-1200's ImStatus 16#FFFF and IM0 zero), then the real CPUs'
values with a made-up serial. A file FIRMWARE_FILE holding a version such as V2.6.1 is the firmware the next power
cycle starts the CPU on, as a firmware update does: `docker exec <mock> sh -c 'echo V2.6.1 > /tmp/kit-firmware'`."""
from __future__ import annotations

import argparse
import os
import struct
import time
from datetime import datetime, timedelta, timezone

from kit_layout import DIAG1200_SIZE, DIAG1500_SIZE, DIAG_SIZE, HEALTH_CLOCK, HEALTH_SIZE, HEALTH_SLOTS, MON_SIZE, RECORD_SIZE, RING_SIZE, build_diag, build_diag_1200, build_diag_1500
from kit_layout import build_health, build_mon, pack_record, stamp


STOP_FILE = "/tmp/kit-stop"
POWER_FILE = "/tmp/kit-powercycle"
CLOCK_FILE = "/tmp/kit-clock-offset"
FIRMWARE_FILE = "/tmp/kit-firmware"
IDENTITY_DELAY_S = 3
# Per family: article number, firmware, the S7-300's module type name, a made-up serial (16 characters, as on the CPUs).
# As read from real CPUs: a CPU 315-2 PN/DP, a 1511-1 PN, a PLCSIM 1214C G2; IDENTITY_1516 a PLCSIM 1516-3 PN/DP.
IDENTITY = {"s7-300": ("6ES7 315-2EH13-0AB0", "V2.6.7", "CPU 315-2 PN/DP", "S C-MOCK31500001"),
            "s7-1500": ("6ES7 511-1AK02-0AB0", "V2.6.0", None, "S V-MOCK15110001"),
            "s7-1200": ("6ES7 214-1BH50-0XB0", "V4.1.0", None, "S V-MOCK12140001")}
IDENTITY_1516 = ("6ES7 516-3AP03-0AB0", "V4.1.0", None, "S V-MOCK15160001")
SIEMENS = 42   # the PI vendor id I&M0 carries
IM_NOT_READ = 0xFFFF


def version_bytes(firmware: str) -> bytes:
    """V2.6.7 -> 'V', 2, 6, 7: SZL 0x0111 index 7 bytes 24-27 and I&M0's Software_Revision alike."""
    return b"V" + bytes(int(x) for x in firmware.lstrip("V").split("."))


def im0(order: str, firmware: str, serial: str, vendor: int = SIEMENS, hw_rev: int = 2) -> bytes:
    """Get_IM_Data IM_TYPE 0 as the kit stores it in DB_PerfDiag.IM0: 54 bytes, no block header."""
    return (struct.pack(">H", vendor) + order.ljust(20).encode() + serial.ljust(16).encode() + struct.pack(">H", hw_rev)
            + version_bytes(firmware) + struct.pack(">HHHHH", 0, 0, 0, 0x0101, 0x001E))


def put_identity(diag: bytearray, family: str, identity: tuple | None = None, status: int = 0) -> None:
    """Write the identity the kit reads after a start into DB_PerfDiag: identity None = not read yet (as FC_PerfBoot
    leaves it). Layout 1: IdOrder (72, SZL 0x0111 index 1), IdFirmware (100, index 7), IdSerial (128, 0x011C index 5),
    IdType (162, 0x011C index 7), 28/28/34/34 bytes, index word first. Layout 2: ImStatus (196) and IM0 (260, 64 bytes);
    a status other than 0 is a read that ended in error, IM0 then stays zero."""
    if family == "s7-300":
        diag[72:196] = bytes(124)
        if identity:
            order, firmware, type_name, serial = identity
            diag[72:74], diag[74:94] = b"\x00\x01", order.ljust(20).encode()
            diag[100:102], diag[124:128] = b"\x00\x07", version_bytes(firmware)
            diag[128:130], diag[130:130 + len(serial)] = b"\x00\x05", serial.encode()
            diag[162:164], diag[164:164 + len(type_name)] = b"\x00\x07", type_name.encode()
        return
    diag[260:324] = bytes(64)
    struct.pack_into(">H", diag, 196, IM_NOT_READ if identity is None else status)
    if identity and status == 0:
        order, firmware, _type, serial = identity
        diag[260:314] = im0(order, firmware, serial, hw_rev=2 if order.startswith("6ES7 511") else 0)


def plc_now() -> datetime:
    """The mock CPU's clock: UTC, behind by the seconds in CLOCK_FILE when that file is there."""
    try:
        with open(CLOCK_FILE) as f:
            behind = float(f.read().strip() or 0)
    except (OSError, ValueError):
        behind = 0.0
    return datetime.now(timezone.utc) - timedelta(seconds=behind)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=102)
    ap.add_argument("--family", choices=("s7-300", "s7-1500", "s7-1200"), default="s7-300",
                    help="s7-1500: DB_PerfDiag layout 2, and OB122 called about 2,000 times a second, as on the bench; "
                         "s7-1200: layout 2 family 1200, one OB83 call, no communication load")
    a = ap.parse_args()
    import snap7   # here, not at the top: the decoder's tests import the identity helpers above without python-snap7
    from snap7.type import SrvArea
    now = datetime.now(timezone.utc)
    boot_date, boot_time = stamp(now)
    big = a.family == "s7-1500"
    mon, health = bytearray(build_mon(boot_date, boot_time)), bytearray(build_health())
    diag = bytearray({"s7-1500": build_diag_1500, "s7-1200": build_diag_1200}.get(a.family, build_diag)(now))
    assert (len(mon), len(health)) == (MON_SIZE, HEALTH_SIZE)
    assert len(diag) == {"s7-1500": DIAG1500_SIZE, "s7-1200": DIAG1200_SIZE}.get(a.family, DIAG_SIZE)
    identity = IDENTITY[a.family]
    put_identity(diag, a.family, None)   # the kit reads it a moment after the start
    srv = snap7.server.Server(log=False)
    srv.register_area(SrvArea.DB, 880, mon)
    srv.register_area(SrvArea.DB, 881, diag)
    srv.register_area(SrvArea.DB, 882, health)
    srv.start(tcp_port=a.port)
    print(f"mock PLC: DB880, DB881, DB882 ({a.family})", flush=True)
    seq, next_close, next_second = 0, time.time() + 1, time.time() + 1
    last = time.time()
    identity_at = last + IDENTITY_DELAY_S
    while True:
        time.sleep(0.01)
        t = time.time()
        gap, last = t - last, t
        if gap > 3 and os.path.exists(POWER_FILE):
            os.remove(POWER_FILE)
            old_boot = struct.unpack_from(">ii", mon, 64)
            struct.pack_into(">iii", diag, 24, *old_boot, seq)
            struct.pack_into(">ii", mon, 64, *stamp(datetime.now(timezone.utc)))
            struct.pack_into(">h", mon, 14, struct.unpack_from(">h", mon, 14)[0] + 1)
            seq = 0
            struct.pack_into(">i", mon, 8, 0)
            struct.pack_into(">h", mon, 6, -1)
            next_close, next_second = t + 1, t + 1
            if os.path.exists(FIRMWARE_FILE):   # a firmware update: the CPU starts on the new one
                with open(FIRMWARE_FILE) as f:
                    identity = identity[:1] + (f.read().strip(),) + identity[2:]
            put_identity(diag, a.family, None)
            identity_at = t + IDENTITY_DELAY_S
            print(f"mock PLC: power cycle after {gap:.1f} s, boot {old_boot} ended at Seq {struct.unpack_from('>i', diag, 32)[0]}, "
                  f"firmware {identity[1]}", flush=True)
            continue
        if os.path.exists(STOP_FILE):
            next_close, next_second = t + 1, t + 1
            continue
        if identity_at is not None and t >= identity_at:   # the kit's identity read after the start ends
            put_identity(diag, a.family, identity)
            identity_at = None
        tick = t >= next_second
        if tick:
            next_second += 1
        limit = struct.unpack_from(">h", health, 4)[0]
        for at in HEALTH_SLOTS.values():
            health_slot(health, at, limit, tick, plc_now())
        struct.pack_into(">ii", health, HEALTH_CLOCK, *stamp(plc_now()))
        if big:   # FC_PerfFault from OB122: the slot's Count and newest stamp, the newest fault and DiagSeq
            n = struct.unpack_from(">i", diag, 160)[0] + 20
            called = stamp(datetime.now(timezone.utc))
            struct.pack_into(">iii", diag, 160, n, *called)
            struct.pack_into(">i", diag, 8, struct.unpack_from(">i", diag, 8)[0] + 20)
            struct.pack_into(">hhii", diag, 12, 122, min(32767, struct.unpack_from(">h", diag, 14)[0] + 20), *called)
        if t >= next_close:
            next_close += 1
            seq += 1
            slot = (seq - 1) % RING_SIZE
            mon[72 + slot * RECORD_SIZE:72 + (slot + 1) * RECORD_SIZE] = pack_record(seq, plc_now(), comm=3.0 if big else -1.0)
            struct.pack_into(">i", mon, 8, seq)
            struct.pack_into(">h", mon, 6, slot)


def health_slot(db: bytearray, at: int, limit: int, tick: bool, now: datetime) -> None:
    """FC_PerfHealth on one slot: Life +0, Echo +1, BadEcho +2, Age_s +4, Losses +6, LastLoss +8/+12, bits +16, PrevEcho +17."""
    life, echo, prev = db[at], db[at + 1], db[at + 17]
    if life == 0:
        db[at] = 1
    elif echo == life:
        db[at] = 1 if life >= 255 else life + 1
        struct.pack_into(">h", db, at + 4, 0)
        db[at + 16] |= 3                     # Healthy, Seen
    elif echo != prev and echo != 0:
        struct.pack_into(">h", db, at + 2, struct.unpack_from(">h", db, at + 2)[0] + 1)
    db[at + 17] = echo
    if tick:
        age = struct.unpack_from(">h", db, at + 4)[0]
        if age < 32767:
            age += 1
            struct.pack_into(">h", db, at + 4, age)
        if db[at + 16] & 1 and age > limit:
            db[at + 16] &= ~1 & 0xFF
            struct.pack_into(">h", db, at + 6, struct.unpack_from(">h", db, at + 6)[0] + 1)
            struct.pack_into(">ii", db, at + 8, *stamp(now))

if __name__ == "__main__":
    main()
