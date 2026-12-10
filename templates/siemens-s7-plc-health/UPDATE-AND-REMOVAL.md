# Update or remove the kit

How to bring a CPU that already runs the health kit to a newer version of it, and how to take the kit out again, for
the three families. The family guides build the kit the first time: [S7-300](s7-300/TIA-PROJECT.md),
[S7-1500](s7-1500/TIA-PROJECT.md), [S7-1200](s7-1200/TIA-PROJECT.md). A step number below ("step 8") is a step of your
family's guide.

**The PLC kit and the broker's notebooks are one version.** The decoder reads the DBs byte by byte and accepts only the
layouts of its own version of this template: each DB's `LayoutVersion` (byte 0) and its size. Take the PLC source, the
notebooks and, if you run them, the historian's SQL and the dashboards from the same version of this folder, and update
them together.

## 1. Before you start

- **Archive the project** (*Project → Archive*). It is your way back.
- **Work in the project the CPU runs.** If you do not have it, use *Online → Upload device as new station* first, and
  keep a copy.
- **Compare the new version with the one your CPU runs:** the new guide's step 8 table against the offsets in your DBs,
  and each DB's `LayoutVersion`, its first tag, against the start value in the new source. The same offsets and the same
  `LayoutVersion` mean the reader needs nothing new for the PLC side. A changed one means the broker side must change in
  the same session (2.5).
- **Read every download's list of actions before accepting it.** Two entries matter:
  - **blocks about to be deleted:** blocks in the CPU that are not in the project. A download replaces what is in the CPU.
  - ***reinitialize*:** that DB's actual values go back to its start values (2.1).
- **Know which change needs a STOP:**

  | Change | S7-300 | S7-1500 | S7-1200 |
  |---|---|---|---|
  | The kit's blocks and OBs, new or changed | the list of actions says | loaded in RUN | some changes only in RUN: plan for a STOP |
  | Hardware configuration: addresses, PUT/GET, access level, NTP | STOP | STOP | STOP |

  An update of the kit is software only. Hardware is downloaded again only when you change it, as in removal (3.2).
- **Choose the moment.** While the CPU is reprogrammed the reader marks it stale or offline for a while (2.4).

## 2. Update

### 2.1 Every family

1. *External source files*: delete the old `health_kit.scl` and add the new one, `plc/health_kit.scl` of your family's
   folder. **Keep its Windows line endings (CRLF):** TIA V15.1 reads the code of a file saved with Unix line endings as
   STL and fails on its first statement.
2. Right-click it, *Generate blocks from source.* The kit's blocks are replaced by name; the source names no block
   numbers, so no block of yours is touched. Read the *Info* tab. Any error: stop, and **read the first error, at the top
   of the list.**
3. **Keep the numbers.** In *Program blocks*, check each of the kit's blocks still has its number from the guide's *The
   blocks at a glance*. A block that is new to the kit gets the next free number: set it from that table, *Properties →
   General → Numbering → Manual.* The broker reads the DBs by number.
4. Check each DB's *Properties → Attributes* against the guide (step 6 on the S7-300, step 5 on the S7-1500 and
   S7-1200): the source sets them, check they held.
5. *Compile → Hardware and software (rebuild all).* An error at a call in one of your OBs means that FC's inputs changed:
   replace the call with the one in the new guide's step 7 (and step 6 for the kit's own OBs on the S7-1500 and S7-1200).
6. Open each DB and compare the *Offset* column with the new guide's step 8 table. **They must match exactly.**
7. *Download to device → Software (only changes).* Read the list of actions (section 1).
8. Confirm it runs: the watch table of step 9.

**A download of *Software (all)* reinitializes the kit's DBs** (seen on a CPU 1511): their actual values go back to the
start values, `RestartCount` starts again at 1, and the previous boot is forgotten. *Retain* keeps values through a power
loss and a STOP to RUN, not through a reinitialization. **A DB whose interface changed** (a tag added, renamed or
retyped) can be reinitialized by the download even with *Software (only changes)*: the list of actions says so. What a
reinitialization costs is the kit's own history in the CPU:

- the boot stamp, the restart count and the previous boot's counters;
- the error-OB counters and the last fault kept for each OB;
- the ring: records the reader had not read yet are gone;
- values you set at run time, such as the histogram edges in `DB_PerfMon.Edges_ms` (step 9): set them again, or set
  them as start values.

What the reader already stored in the historian stays.

### 2.2 S7-300

- **The calls stay as they are:** OB1, OB100 and the error OBs keep their networks, unless the compile reports a call
  (2.1, step 5).
- **`DB_PerfDiag` from before the module type name:** an older kit has `IdStation` (the station name) where this one has
  `IdType`, at the same offset, 162. The reader needs nothing new for it, but TIA may reload `DB_PerfDiag` with its start
  values at the download: the stored last fault and the previous boot's counters then reset, once.
- **The identity is read at the next start.** After the download, do one STOP → RUN (*Online tools* task card → *CPU
  operator panel*), then check `IdOrder`, `IdFirmware` and `IdType` in step 9's watch table: filled within 10 seconds.
- `plc/read_probe.scl` is not part of the kit. If it is still loaded, remove it as the guide's last section says.

### 2.3 S7-1500 and S7-1200

- **OB880 and OB884 stay,** and so does the call at the end of each error OB. The update replaces the blocks they call.
- **A kit from before the identity read** lacks `FB_PerfIdentity` and its instance DB `IDB_PerfIdentity`. Both come
  with the new source: number both **888**. If TIA refuses `IDB_PerfIdentity`, use the fallback in step 4.
- **The identity read starts by itself** after the download, without a STOP to RUN: `DB_PerfDiag.ImStatus` reads `0`
  within seconds (step 9).
- **The download.** An S7-1500 loads new and changed blocks and new OBs in RUN. An S7-1200 loads only some changes in
  RUN (step 8): plan the download with the CPU in STOP, and let the list of actions decide.
- **S7-1200 with `DB_PerfMon` not retained** (step 5): values you set there at run time are lost at every start anyway;
  keep the histogram edges as start values.

### 2.4 What the reader shows

**During the download.** A CPU being reprogrammed is briefly unreachable. The path's `DeviceStatus` turns `stale` after
20 s without a good read and `offline` after 90 s, and back to `online` with the first good read. A download that stops
the CPU shows as `CpuScanning` false; on a CPU 1511 a STOP was seen 11 to 19 s after it, and a STOP of about 10 s can
pass without a `CpuScanning` change. Its new boot is still recorded. The historian keeps what it stored before.

**After it:**

- **A new boot** after a STOP to RUN, or after a reinitialization of `DB_PerfMon` (2.1), there with `RestartCount` 1
  and no previous boot.
- **The identity:** a kit that reads it for the first time fills `_nameplate` once the CPU has reported it, and the
  identity history gets its first rows, shown as *(first reading)*. A first reading is no change: the *identity changed*
  alert stays quiet.
- **A changed layout before the broker has the new notebook:** the decoder refuses that DB with
  `layout: version <n>, <bytes> bytes` in its `…/<Kind>/decoded` message and in the historian's `plc_read.error`, and
  that DB's leaves stand. Nothing else breaks, and it ends when the broker side of the same version is deployed (2.5).

### 2.5 The broker side

1. **Update the CPUs first, then the historian, then the broker, in one session.**
2. **The historian:** apply the new version's SQL. Every file is idempotent: run them again, in the order
   [`sql/README.md`](sql/README.md) gives.
3. **The notebook:** the family notebook of the same version. Carry your own edits over into it: the UNS root, the
   route's address, the decoder's `PLCS` and `ORDER_TABLE`, and for an S7-1200 the three changes the README lists. Deploy
   it in the notebook's order: Models, Python, Routes, Actions, Rules.
4. **The dashboards,** if you run them: the new version's `grafana/provisioning/` ([`grafana/README.md`](grafana/README.md)).
5. **After deleting and adding actions,** restart the broker and read `/license` on the ops port. Measured on 2.22.0
   Community: after `-removeAction` the usage figure stops counting route events and the broker accepts more actions
   than the tier allows; at its next restart it skips every route, and only the broker log says so.

## 3. Remove

**Remove the broker side first** (3.4), so that nothing reads DBs that are about to go: until it is gone, the reads fail,
the PLC's paths go offline and its alerts fire.

In TIA, **delete from the top down:** the calls, then the OBs, the FCs and the FB, the DBs, and the types last. A block
that is still called or used does not compile without what it calls. Then one compile and one download.

### 3.1 S7-300

1. **OB1:** delete the network *Performance Monitor* (`FC_PerfMon`).
2. **OB100:** delete the network *Performance Boot Log* (`FC_PerfBoot`).
3. **OB80, OB82, OB86:** delete the network *Performance Diagnostic* (`FC_PerfFault`). An OB you created for the kit
   (step 3) and that holds nothing else: delete the whole OB, with its *Stop the CPU, as with no OB* network. The CPU
   then reacts as with no OB, which that `STP` reproduced. In an OB that stays, leave the `STP` network unless you know
   the OB's reaction before the kit: removing it changes what the CPU does on that fault.
4. **The FCs:** `FC_PerfMon` (880), `FC_PerfDiag` (881), `FC_PerfHealth` (882), `FC_PerfStamp` (883), `FC_PerfBoot`
   (884), `FC_PerfFault` (885).
5. **The DBs:** `DB_PerfMon` (880), `DB_PerfDiag` (881), `DB_PerfHealth` (882).
6. **The types,** under *PLC data types*: `typPerfRecord`, `typPerfHealthSlot`, `typPerfClock`.
7. The read test, if it is loaded: its OB1 network, `FC_ReadProbe`, `DB_ReadProbe`, `typProbeStripe`.
8. *Compile → Hardware and software (rebuild all)*, then *Download to device.* The list of actions names the kit's blocks
   as to be deleted, and nothing else.

**Nothing to undo in the hardware for the kit:** an S7-300 has no PUT/GET setting (step 6). The PN address, the clock
and NTP serve more than the kit: leave them. If you lowered the CPU's protection level for the kit (step 2), set it back;
that is a hardware download, with the CPU in STOP.

### 3.2 S7-1500

1. **Each error OB** (OB80, OB82, OB83, OB86, OB121, OB122, as far as the project has them): delete the kit's call at its
   end, the `FC_PerfFault` or `FC_PerfFaultClassic` network or SCL lines. An error OB you created only for the kit (step
   7.6): delete the whole OB, with its `STP` lines. The CPU then reacts as with no OB, which those lines reproduced.
2. **The kit's OBs:** `OB_PerfMon` (OB880) and `OB_PerfBoot` (OB884). Your OB1 and OB100 stay as they are.
3. **The FCs and the FB:** `FC_PerfMon` (880), `FC_PerfDiag` (881), `FC_PerfHealth` (882), `FC_PerfStamp` (883),
   `FC_PerfBoot` (884), `FC_PerfFault` (885), `FC_PerfFaultClassic` (887), `FB_PerfIdentity` (888).
4. **The DBs:** `DB_PerfMon` (880), `DB_PerfDiag` (881), `DB_PerfHealth` (882), `IDB_PerfIdentity` (888). This frees
   about 8.7 KB of retentive memory.
5. **The types,** under *PLC data types*: `typPerfRecord`, `typPerfHealthSlot`, `typPerfClock`, `typPerfFaultSlot`.
6. *Compile → Hardware and software (rebuild all)*, then *Download to device.* The list of actions names the kit's blocks
   as to be deleted, and nothing else.
7. **Undo step 2 if nothing else uses it.** An HMI, a SCADA system or another reader may use PUT/GET too: *Online &
   diagnostics → Connection information* shows the partners connected now. Then untick *Permit access with PUT/GET
   communication from remote partner*, and set the access level or the access control back to what it was. This is the
   hardware configuration: download it with the CPU in STOP.

### 3.3 S7-1200

As the S7-1500, with these differences:

1. **The error OBs** are OB80, OB82, OB83 and OB86: delete the `FC_PerfFault` call at the end of each. An OB you created
   only for the kit (step 7.3): delete it whole.
2. **The kit's OBs:** `OB_PerfMon` (OB880) and `OB_PerfBoot` (OB884).
3. **The FCs and the FB:** `FC_PerfMon` (880), `FC_PerfDiag` (881), `FC_PerfHealth` (882), `FC_PerfStamp` (883),
   `FC_PerfBoot` (884), `FC_PerfFault` (885), `FB_PerfIdentity` (888). There is no `FC_PerfFaultClassic`.
4. **The DBs and the types:** as the S7-1500, items 4 and 5.
5. **Compile and download** with the CPU in STOP if the list of actions asks for it, then **undo step 2** as the
   S7-1500, item 7.

### 3.4 The broker side

**One PLC of several:** remove its own entities, here for `PLC02`:

- its six actions: `S7PLC02ReadTick`, `S7PLC02Decode`, `S7PLC02Echo`, `S7PLC02Scan`, `S7PLC02Liveness`, `S7PLC02Uns`;
- its route per path: `S7PLC02PN`, and for an S7-300 read over MPI as well its second route (`S7PLC01MPI` in the
  S7-300 notebook);
- its entry in the decoder's `PLCS`: deploy the decoder cell again without it.

**The last PLC:** also the shared entities: the action `S7FleetIndex` and the panel `S7Fleet`, the store route `S7Store`,
the decoder `S7PerfDecode`, and the Rule `S7RawPlanePublish` where you deployed it (Growth or Enterprise).

Remove them in the Hub, or with the broker's remove commands: `-removeAction <name>` for each action, `-removeRoute <name>` for each
route, `-removePython <name>` for the decoder, `-removePanel <name>` for the fleet panel and `-removeRule <name>` for the
Rule. Then restart the broker and
read `/license` on the ops port (2.5, item 5).

**The retained topics stay.** Each leaf under `acme/site01/Automation/<PLC>/`, the PLC's `_nameplate`, each path's
`_asset` and `DeviceStatus` are retained, and with durability on (as in `compose/broker-config.json`) they survive a
restart. With the actions gone nothing updates them, so a client, the fleet panel included, keeps seeing the PLC's last
state as its current one. Clear each with an empty (zero-length) retained publish to the same topic.

**The historian keeps its data.** Every row stays, under the PLC's `plc_id`. The fleet page and the alert rules list the
PLCs of `plc_registry`, so a removed PLC stays there as unreachable and its *PLC unreachable* rule fires. To take it off,
delete its row from `plc_registry` with a role that may (the store's writer role only inserts). The decoder registers a
PLC again only if it reads one with that `plc_id`.

## 4. What was tested

An update of the kit in place, in a CPU that already ran an older version, on:

- a CPU 315-2 PN/DP, TIA Portal V15.1: the identity read at the next STOP → RUN;
- a CPU 1511-1 PN, firmware V2.6, TIA Portal V15.1 Upd8: `IDB_PerfIdentity` generated from the source and downloaded;
  a *Software (all)* download reinitialized the kit's DBs;
- a simulated CPU 1516-3 PN/DP and a simulated CPU 1214C G2, firmware V4.1, TIA Portal V21 with S7-PLCSIM Advanced V8.0
  Upd1: the identity read started by itself.

On the CPU 315-2 PN/DP and the CPU 1511-1 PN, an earlier update made `DB_PerfHealth` grow to layout 2, both CPUs and the
broker in one session (2026-12-07). Removal as described here has not been run on a CPU: it reverses the steps of each
family's guide.
