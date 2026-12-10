# S7-1500 kit: notes and bench evidence

The background to [TIA-PROJECT.md](TIA-PROJECT.md), the step-by-step guide: where the kit has run, what was measured, and
why each step is as it is. Nothing here is needed to follow the guide.

## Where it has run

- **CPU 1511-1 PN**, `6ES7 511-1AK02-0AB0`, firmware V2.6, in TIA Portal V15.1, added to a project that already ran a
  program (migrated from an S7-300). The source generates without errors and runs on the CPU, `FC_PerfFaultClassic`
  included: it compiles there and recorded a classic OB122 on the CPU.
- **Simulated CPU 1516-3 PN/DP**, `6ES7 516-3AP03-0AB0`, firmware V4.1, in S7-PLCSIM Advanced V8.0 Upd1 with TIA Portal
  V21 Upd3, read over PN.
- **The identity read** (`FB_PerfIdentity`, `Get_IM_Data` as a multi-instance in an FB) read the CPU's I&M0 on both
  (2026-12-09): `ImStatus` 0, maker id 42. `IDB_PerfIdentity`, the one DB the source writes as an instance, was generated
  from the source on both: in TIA V15.1 Upd8, downloaded to the CPU 1511-1 PN, and in TIA V21 on the simulated 1516 (the
  guide's step 4 has the fallback should a TIA refuse it).
- **A firmware change is recorded by itself** (2026-12-09, the simulated CPU 1516): its firmware set in TIA from V4.1 to V3.1
  and back, each a download and a start. The CPU reported the firmware it was set to after each start, and the record of
  identity changes got one row per change (`V4.1.0 → V3.1.0`, then `V3.1.0 → V4.1.0`), each under the start it was first
  read in. PLCSIM Advanced builds the simulated CPU anew for another firmware, so this shows the record follows the
  reported value; on hardware the same rows come from a firmware update.

## The access settings, by version (step 2.3)

- **Up to TIA V18, or a CPU below firmware V3.1:** the CPU's *Protection & Security → Access level* decides. PUT/GET needs
  an access level other than *No access (complete protection)* (Siemens' S7-1200 System Manual V4.6, §6.8.4.1, and
  Siemens' forum answers for the S7-1500).
- **TIA V19 or newer with firmware V3.1 or newer** (S7-1200: V4.7): the access level a partner gets without a password is
  the function rights of the user **Anonymous**, set under *Security settings → Users and roles* (TIA's own text on the
  *Access control* page says so). A new project starts at *No access*, so PUT/GET is refused until either access control
  is disabled or Anonymous is given a runtime right of the *Access level* group. On the bench's simulated CPU 1516 (TIA V21,
  firmware V4.1) *Disable access control* with PUT/GET ticked is what runs.
- The guide asks for **Full access** for Anonymous because the reader writes the health loop's echo byte. Siemens' forum
  says PUT/GET works at every level except *No access*; whether a lower level (*HMI access*, *Read access*) also lets the
  echo through has not been measured on the bench.

## The blocks, in more detail

**The source file holds the work, the OBs only start it.** `plc/health_kit.scl` generates the four types, the three DBs the reader reads, the seven FCs, and one FB with its instance DB. No OB is in it: `OB_PerfMon` and `OB_PerfBoot` are two one-line blocks you create in TIA, where an OB gets its kind (program cycle, startup), and each only calls the FC of the same name and number. So `OB_PerfBoot` (OB884) is the CPU's entry at startup, and `FC_PerfBoot` (FC884) is the code it runs.

**A DB has the same number as the FC that writes it, and an OB the number of the FC it calls.** The `880` range is used because even crowded programs rarely reach it. 886 is kept free for a later block; 888 is the identity read's FB and its instance DB.

- `FC_PerfMon` measures the cycle with `RUNTIME` and closes one record per second into `DB_PerfMon`, the header and the ring of cycle records, with the communication load from `RT_INFO`. It runs the two below it. Every cycle it also stamps the CPU's clock into `DB_PerfHealth`, for `ClockSkew`.
- `FC_PerfDiag` reads the CPU's LEDs and `RT_INFO`'s cycle figures every 2 seconds into `DB_PerfDiag`. That DB also holds one slot per error OB, the previous boot's counters and the CPU's identity.
- `FB_PerfIdentity` reads **the CPU's own identity** after every start, with `Get_IM_Data`: its I&M0 data (manufacturer, order number, firmware version, hardware revision, serial number) into `DB_PerfDiag.IM0`, so the reader shows what the CPU says and a firmware update shows by itself. **It needs nothing from you:** `FC_PerfDiag` calls it with the CPU identifier `OB_PerfMon` already passes (`"Local~Common"`). It runs through its own instance DB, `IDB_PerfIdentity`, because `Get_IM_Data` needs one; it reads once after each start and tries again every 2 seconds until a read succeeds.
- `FC_PerfHealth` runs the health loop in `DB_PerfHealth`, one counter per reading path.
- `FC_PerfStamp` gives the CPU's clock, UTC, as two DINTs. `FC_PerfBoot` keeps the previous boot's counters and stamps the new boot. `FC_PerfFault` counts and records one error-OB call; `FC_PerfFaultClassic` does the same for an OB with classic start information, into the same slot, marked as such.
- *PLC data types* holds `typPerfRecord`, `typPerfHealthSlot`, `typPerfClock` and `typPerfFaultSlot`, which have no number.

## The clock (step 3)

**Good engineering practice: synchronise every CPU from NTP, not only this one.**
- **A clock set by hand is right only at that moment.** A CPU's clock drifts, and a simulated CPU's clock stands still while its host sleeps.
- **With NTP, the stamps line up:** the kit's records, the diagnostic buffer, the broker and the historian, across every CPU of the plant. That is what lets you put an event in the buffer next to a record or an alert.
- **Use a time server on the machine network** that the CPU reaches: the plant's own, or an edge or gateway that serves NTP. Enter as many as you have. The addresses are your plant's: this guide gives none.
- **The CPU's time zone does not matter to the kit,** which stamps UTC.
- **The kit tells you how well it works:** it stamps the CPU's clock every cycle into `DB_PerfHealth`, and the broker's `ClockSkew` is that clock against its own.

Set up this way on a CPU 1511-1 PN (firmware V2.6) and on a simulated CPU 1516-3 PN/DP in S7-PLCSIM Advanced V8.0 Upd1. The simulated CPU's clock, set by hand, was 27 s behind after an hour and a half. Once it was synchronised, records reached the broker 0.5 to 0.6 s after their stamp.

## The error OBs (step 7)

On the bench, a project migrated from an S7-300 had S7-1500 start information in OB80, OB83 and OB121 and the classic one
in OB82, OB86 and OB122. Both functions write the same slot of `DB_PerfDiag`, each in its own form, and the reader tells
them apart.

`FC_PerfFaultClassic` takes the classic start information as it lies in the OB's Temp section: each input is named after
its byte and has the type of the tag found there, so the call needs no conversion. `%LW8` and `%LW10` address bytes 8 to
11 directly because in OB82 those bytes are 24 single `Bool` tags plus the module type, in OB86 an `Array[0..31] of Bool`,
and in OB80 four `Byte` tags: none is one `Word` tag. An OB with classic start information has standard access, where TIA
allows such an address. The warning "The address is not occupied by a tag" was measured in TIA V15.1 on OB82 and OB86.
With `16#0` instead (the fallback, and the SCL form of 7.4), only those bytes are lost: OB82's fault bits, OB86's station,
OB80's start event and OB.

### What each form records

Both forms keep the calls since the boot and the UTC stamp of the newest call. The OB number is the slot's, so neither keeps it; nor the priority, nor the OB's own `DATE_TIME`.

| OB | S7-1500 start information (`FC_PerfFault`) | Classic start information (`FC_PerfFaultClassic`) | Classic, not kept (no room) |
|---|---|---|---|
| OB80 | `Fault_ID`, `Csg_OBnr`, `Csg_Prio` | `FLT_ID`; `ERROR_INFO` (with `16#01`, the cycle time in ms); the start event that caused it (`ERR_EV_CLASS`, `ERR_EV_NUM`); the OB and its priority (`OB_NUM`, `OB_PRIORITY`) | – |
| OB82 | `IO_state`, `LADDR`, `Channel` | `EV_CLASS` (incoming or outgoing), `FLT_ID`; the module address and whether it is an input or an output module (`MDL_ADDR`, `IO_FLAG`); every fault bit of bytes 8, 10 and 11 and the module class of byte 9 | – |
| OB83 | `Event_Class`, `Fault_ID`, `LADDR` | `EV_CLASS`, `FLT_ID`; the module address, input or output (`MDL_ADDR`, `MDL_TD`); `RACK_NUM` (rack, DP or PROFINET station); `MDL_TYPE` | `OB83_RESERVED_1` (module or submodule) |
| OB86 | `Event_Class`, `Fault_ID`, `LADDR` | `EV_CLASS`, `FLT_ID`; `MDL_ADDR` (the IM, DP master or IO controller); `RACKS_FLTD` (which rack, or which DP or PROFINET station) | – |
| OB121 | `Fault_ID`, `BlockNr`, `BlockType`, `Area` | `SW_FLT`; the block (`BLK_TYPE`, `BLK_NUM`); the memory area and access type (`RESERVED_1`); `FLT_REG` (the wrong address, number or register) | `PRG_ADDR` |
| OB122 | `Fault_ID`, `BlockNr`, `BlockType`, `Area` | `SW_FLT` (reading or writing); the block (`BLK_TYPE`, `BLK_NUM`); the memory area and access type (`MEM_AREA`); **the failing address (`MEM_ADDR`)** | `PRG_ADDR` |

**Measured and from documentation.** The classic interfaces of OB82, OB86 and OB122 are as a migrated project on a CPU 1511 with firmware V2.6 declares them. Classic OB80, OB83 and OB121 were not in that project: their tags are taken from Siemens' S7-300/400 manual (*System Software for S7-300/400, System and Standard Functions*, Volume 1/2, chapter 1). The meaning of each classic code is from that manual too; **Seen on the CPU:** a classic OB122 delivers what the manual says: event class `16#29`, `SW_FLT` `16#42` (I/O access error, reading), the block type and number of the block that made the access, the memory area and the address. A classic OB82 and OB86 have not been called on the bench yet, so their values are still from the manual only.

### Seen on the CPU 1511-1 PN, with an ET 200MP station (IM 155-5 PN)

- **A station's cable pulled:** OB86 `Event_Class` `39` / `Fault_ID` `CB` (*PROFINET IO device failure*), then `38`/`CB` on its return. The CPU stays in RUN, and the kit's OB86 slot holds the IM's hardware identifier.
- **A module pulled from the station:** OB83 `39`/`51` (*IO module removed*). The CPU stays in RUN, but the whole station's I/O stops for about 5 s, at the pull and again at the plug.
- **A module pulled from or plugged into the CPU's own rack in RUN stops the CPU,** configured or not: *Hardware configuration error: Removal (Plugging) of hardware component not permitted*, then a system STOP. No error OB is called, so the kit sees only the restart, and the cause is in the diagnostic buffer alone.
- **A STARTUP waits for an absent PROFINET device,** up to about a minute, before RUN. `OB_PerfBoot` runs at the end of STARTUP, so the boot stamp is the moment of RUN.

Siemens' system manual says front connectors and I/O modules are removed and inserted only with the voltage switched off. These were bench tests, not a procedure.

## In STOP, and the cost of an error OB

**In STOP the kit's DBs keep their last values.** The program writes them, and the program does not run in STOP: `Seq` stands still, and `DB_PerfDiag.Led` still says RUN. A reader must take the CPU's state from `Seq` (no new record while the reads still answer means the CPU is not scanning) and never from the stored LEDs. The DBs stay readable in STOP.

**An error OB that is called all the time costs cycle time.** Measured with an existing program that reads I/O which is not wired, about 1,900 OB122 calls a second: the average cycle rose from 19.8 ms to 24.9 ms once each call ran `FC_PerfFaultClassic`, about 0.1 ms a call. The kit counted every call. In a healthy program an error OB is called rarely and the cost is not measurable.

**The histogram's default edges,** `2 | 5 | 10 | 20 | 40 | 60 | 100` ms, separate an idle CPU from one running a real program.

## Reinitialization

A download of *Software (all)* reinitializes the kit's DBs (seen on a CPU 1511): their actual values go back to the start
values, so `RestartCount` starts again at 1 and the previous boot is forgotten. *Retain* keeps values through a power loss
and a STOP to RUN, not through a reinitialization. To update or remove the kit: [UPDATE-AND-REMOVAL.md](../UPDATE-AND-REMOVAL.md).

## A new project for a simulated CPU

A project created from scratch for the simulated CPU 1516 (TIA V21, PLCSIM Advanced V8.0 Upd1, 2026-12-10) refused the
download, firmware V3.1 and V4.1 alike: "'FC_PerfStamp [FC883]' cannot be simulated", then the same for `Main [OB1]`, with
the block's *Can be simulated with SIMATIC S7-PLCSIM* greyed out. The project setting *Support simulation during block
compilation* (*Properties → Protection*) was off; it decides it for every block. The bench's earlier project had it on.
