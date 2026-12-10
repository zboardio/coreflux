# S7-1200 kit: notes and bench evidence

The background to [TIA-PROJECT.md](TIA-PROJECT.md), the step-by-step guide: where the kit has run, what was measured, and
why each step is as it is. Nothing here is needed to follow the guide.

## Where it has run

- **Simulated CPU 1214C AC/DC/Rly**, `6ES7 214-1BH50-0XB0`, of the G2 generation, firmware V4.1, in S7-PLCSIM Advanced
  V8.0 Upd1 with TIA Portal V21 Upd3, read over PN. The whole kit runs there, the identity read included:
  - read whole every 10 seconds by a Coreflux 2.22 broker into the historian for hours, with no read error and no record
    missing;
  - a STOP to RUN gave a new boot whose stamp equals the CPU's diagnostic buffer to the millisecond, the restart count one
    higher and the previous boot kept;
  - `FB_PerfIdentity` read the CPU's I&M0 with `Get_IM_Data` on `Local~Common` (2026-12-09): `ImStatus` 0, maker id 42,
    the order number above, firmware V4.1.0.
  - its LEDs read by `LED` on `Local~Common` (2026-12-09): `RUN green, STOP off, ERROR off, MAINT off` in RUN.
- **The source** compiled in TIA Portal V20 before the identity read was added; as it is now, it runs in TIA V21.
  `IDB_PerfIdentity`, the one DB the source writes as an instance, was generated from the source in TIA V15.1 Upd8
  (a CPU 1511-1 PN) and in TIA V21 (a simulated CPU 1516-3 PN/DP); the guide's step 4 has the fallback if a TIA refuses it.
- **Not run yet on a first-generation CPU**, the one the guide is written for. What the guide says about that generation
  is from Siemens' documentation until a bench confirms it, and the places most likely to need a correction are marked
  *to confirm*. The G2 has more memory and may name tags differently.

## The access settings, by version (step 2)

- **Up to TIA V18, or a first-generation CPU below firmware V4.7:** the CPU's *Protection & Security → Access level* decides. PUT/GET needs
  an access level other than *No access (complete protection)* (Siemens' S7-1200 System Manual V4.6, §6.8.4.1).
- **TIA V19 or newer with a first-generation CPU on firmware V4.7 or newer, and the G2 (*to confirm* for the G2):** the access level a partner gets without a password is the
  function rights of the user **Anonymous**, set under *Security settings → Users and roles*. A new project starts at
  *No access*, so PUT/GET is refused until either access control is disabled or Anonymous is given a runtime right of the
  *Access level* group.
- The guide asks for **Full access** for Anonymous because the reader writes the health loop's echo byte. Whether a lower
  level also lets the echo through has not been measured on the bench.

## The blocks, in more detail

**The source file holds the work, the OBs only start it.** `plc/health_kit.scl` generates the four types, the three DBs
the reader reads, the six FCs, and one FB with its instance DB. No OB is in it: `OB_PerfMon` and `OB_PerfBoot` are two
one-line blocks you create in TIA, where an OB gets its kind (program cycle, startup), and each only calls the FC of the
same name and number.

**A DB has the same number as the FC that writes it, and an OB the number of the FC it calls.** The `880` range is used
because even crowded programs rarely reach it, and it is the range of the S7-1500 kit, so one reader configuration serves
both families. 886 and 887 are kept free; 888 is the identity read's FB and its instance DB, as on the S7-1500.

- `FC_PerfMon` measures the cycle with `RUNTIME` and closes one record per second into `DB_PerfMon`, the header and the
  ring of cycle records. It runs the two below it. Every cycle it also stamps the CPU's clock into `DB_PerfHealth`, for
  `ClockSkew`.
- `FC_PerfDiag` reads the CPU's LEDs every 2 seconds into `DB_PerfDiag`, with the cycle figures. That DB also holds one
  slot per error OB, the previous boot's counters, a copy of `DB_PerfMon`'s boot facts and the CPU's identity.
- `FB_PerfIdentity` reads **the CPU's own identity** after every start, with `Get_IM_Data`: its I&M0 data (manufacturer,
  order number, firmware version, hardware revision, serial number) into `DB_PerfDiag.IM0`, so the reader shows what the
  CPU says and a firmware update shows by itself. `FC_PerfDiag` calls it with the CPU identifier `OB_PerfMon` already
  passes (`"Local~Common"`). It runs through its own instance DB, `IDB_PerfIdentity`, because `Get_IM_Data` needs one;
  it reads once after each start and tries again every 2 seconds until a read succeeds.
- `FC_PerfHealth` runs the health loop in `DB_PerfHealth`, one counter per reading path.
- `FC_PerfStamp` gives the CPU's clock, UTC, as two DINTs. `FC_PerfBoot` keeps the previous boot's counters and stamps
  the new boot. `FC_PerfFault` counts and records one error-OB call.
- *PLC data types* holds `typPerfRecord`, `typPerfHealthSlot`, `typPerfClock` and `typPerfFaultSlot`, which have no
  number.

## The clock (step 3)

**Good engineering practice: synchronise every CPU from NTP, not only this one.**
- **A clock set by hand is right only at that moment.** A CPU's clock drifts, and a simulated CPU's clock stands still
  while its host sleeps.
- **With NTP, the stamps line up:** the kit's records, the diagnostic buffer, the broker and the historian, across every
  CPU of the plant. That is what lets you put an event in the buffer next to a record or an alert.
- **Use a time server on the machine network** that the CPU reaches: the plant's own, or an edge or gateway that serves
  NTP. Enter as many as you have. The addresses are your plant's: this guide gives none.
- **The kit tells you how well it works:** it stamps the CPU's clock every cycle into `DB_PerfHealth`, and the broker's
  `ClockSkew` is that clock against its own.

On the simulated CPU 1214C G2 the clock, set by hand, was 52 s off; once synchronised, records arrived within a second of
their stamp. The S7-1500 kit, set up the same way on a CPU 1511-1 PN and on a simulated CPU 1516-3 PN/DP: the simulated
CPU's clock, set by hand, was 27 s behind after an hour and a half; once synchronised, records reached the broker 0.5 to
0.6 s after their stamp. Not tried on a first-generation S7-1200 yet.

## In STOP

**In STOP the kit's DBs keep their last values.** The program writes them, and the program does not run in STOP: `Seq`
stands still, and `DB_PerfDiag.Led` still says RUN. A reader must take the CPU's state from `Seq` (no new record while
the reads still answer means the CPU is not scanning) and never from the stored LEDs. The DBs stay readable in STOP.

**The histogram's default edges,** `2 | 5 | 10 | 20 | 40 | 60 | 100` ms, separate an idle CPU from one running a real
program.
