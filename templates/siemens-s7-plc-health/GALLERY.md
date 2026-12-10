# Gallery submission: templates.coreflux.org

This template's entry on templates.coreflux.org: the submission form field by field, in the form's order, then the
page text under `## Content`. The gallery hands out only the notebooks and this page, so the Content is self-contained
about the template; the rest of this folder is the fuller record.

| Field | Limit | Value |
|---|---|---|
| Title * | ≤ 75 | Siemens S7 PLC health: cycle times, error OBs and a health loop |
| Short description * | ≤ 100 | Cycle times, error OBs, LEDs and a health loop from S7-300/1200/1500 PLCs to a UNS and TimescaleDB. |
| Content | Markdown | the `## Content` section below |
| Category | one | Manufacturing |
| Broker version * | one | v2.22.0 |
| Difficulty * | one | advanced |
| GitHub repository | optional | https://github.com/zboardio/coreflux/tree/main/templates/siemens-s7-plc-health |
| Tags | ≤ 8 | `PLC` · `siemens-s7` · `industrial` · `health monitoring` · `uns` · `Python` · `timescaledb` · `grafana` |
| .lotnb files | ≤ 5, ≤ 5 MB each | `siemens-s7-plc-health-s7-300.lotnb` · `siemens-s7-plc-health-s7-1500.lotnb` · `siemens-s7-plc-health-simulator.lotnb` |

**Broker version:** declare **v2.22.0**, which the form offers since December 2026. The notebooks need 2.22 or newer
and are verified on 2.22.0. Never pick an older version: the notebooks do not run there.
**Tags:** every tag is one the gallery already uses, spelled as it is there.

## Content

## Summary

Health, cycle-time metrics and diagnostics from **Siemens S7 PLCs**, read with the broker's native `SIEMENS_S7` connector into a **Unified Namespace** and a TimescaleDB historian. One template for three PLC families: the **S7-300** (and the S7-400 by the same rules), the **S7-1500** from firmware V2.x, and the **S7-1200**, which uses the S7-1500 notebook with three changes. No licence and no Web API in the PLC.
A small set of blocks in the PLC measures every cycle, counts every call of each error OB with its start information, reads the CPU's own LEDs, and closes one record a second in a ring. The broker reads the whole ring in one request, so nothing is lost between two reads. The PLC also shows a counter that the broker writes straight back: when the echo stops, or a wrong value comes back, you know the data path is broken although the reads look fine.
It is the pattern we run on a real CPU 315-2 PN/DP, read over PN and MPI at once, and on a real CPU 1511-1 PN with firmware V2.6 inside an existing program, generalised to one example PLC per family. The same data, live and public: https://plcsfleethealth.zboardio.com

## Key features

- **Every cycle, in the PLC:** the minimum, average and maximum cycle time per second and a histogram, the communication load on an S7-1500, the boot stamp and the previous boot's counters.
- **Nothing lost between reads:** a ring of 120 one-second records, read whole every 30 s, so a gap in the reads of up to 90 s loses nothing; a read that is not atomic is handled by a read contract that refuses half-written and stale records and counts each refusal.
- **Error OBs counted, not sampled:** OB80, OB82 and OB86 on an S7-300; OB80, OB82, OB83 and OB86 on an S7-1200; OB80, OB82, OB83, OB86, OB121 and OB122 on an S7-1500, each with its newest start information in Siemens' words, in both the S7-1500 and the classic S7-300/400 form.
- **The diagnostic buffer with Siemens' texts** on an S7-300: the newest ten entries, and for a restart the cause of the STOP before it.
- **The CPU's LEDs, by name:** SF, RUN, STOP, FRCE, BF1 and BF2 on a CPU 315-2 PN/DP (each S7-300 reports its own set); RUN, STOP, ERROR and MAINT on an S7-1200 or S7-1500 (their two-colour RUN/STOP LED is given as RUN and STOP, so nobody has to ask which it is), one text leaf per PLC with colour and flashing. In STOP it shows only what can be known from outside.
- **The PLC says who it is:** after every start the CPU reads its own identity, and the broker publishes it as a retained `_nameplate`: the maker, the model, the order number and the firmware as the CPU reports them or as its order number gives them, null for what it does not report and never a configured stand-in; the family and whether the CPU is a simulator are configured. A firmware update always restarts the CPU, so it shows by itself, and the historian keeps one row per change with the start it was first seen in.
- **A live fleet panel in the Hub:** every PLC and path in one table, worst first, with the CPU state, the LEDs, the health loop and the newest fault, built from the UNS and not from the database. A new PLC appears in it by publishing.
- **A health loop per path:** the PLC's `Life` byte comes back as `Echo`; the PLC moves on only when it sees its value return, so a dead action, a refused write or a second writer shows even while the reads look healthy.
- **STOP seen from outside:** the DBs stay readable in STOP, so a frozen record counter with the path still online means the CPU is not scanning.
- **A historian that keeps facts and evidence apart:** every record once, whichever path delivered it, and per path when it arrived and its hash; roll-ups at 5 minutes and 1 hour, the raw rows for 180 days.
- **A simulator** that answers the routes' reads byte for byte, so everything after the route runs with no PLC.

## Who is this for?

Automation and maintenance engineers who want to know how their Siemens PLCs are doing, from the outside and over time: cycle-time drift, error OBs a program calls thousands of times a second, restarts and their causes, a CPU in STOP, a communication path that fails quietly. Also anyone who has to judge PLCs without a recent firmware or a Web API.

## What you will see

- `acme/site01/Automation/PLC01/PN/CycleAvg` as `{"value":0.48,"timestamp":"2026-11-03T12:00:02.000Z","datatype":"number","status":"Good","units":"ms"}`, stamped with the PLC's own time of the record.
- On an S7-300, `LastDiagEvent`: `0x4302, Mode transition from STARTUP to RUN`; after a restart the entry before it names the STOP's cause.
- On an S7-1500, `LastFault`: `OB122, fault id 0x42 I/O access error, reading, FC 72, area 0x01 Direct (peripheral) access to inputs, 420 calls since the boot`, and `OB122Events` counting.
- Per path, three verdicts from the broker: `CpuScanning`, `Health` with `ok`, `stalled`, `corrupt` or `unknown`, and `DeviceStatus` with `online`, `stale` or `offline`.
- Per PLC, its identity as the CPU reports it, retained at `acme/site01/Automation/PLC02/_nameplate`: `{"schemaVersion":1,"deviceTag":"PLC02","deviceSimulated":false,"manufacturerName":"Siemens","manufacturerProductDesignation":"CPU 1511-1 PN","manufacturerProductFamily":"SIMATIC S7-1500","manufacturerProductArticleNumber":"6ES7 511-1AK02-0AB0","deviceFirmwareVersion":"V2.6.0","timestamp":"…"}`.
- In TimescaleDB: one row a second per PLC, every read with its duration and what it refused, every verdict change, every error-OB call and buffer entry with its text, the fleet in one row per PLC, and each PLC's identity with every change of it.

## Architecture

**The read chain**
- The read tick publishes one read request every 10 s, in turn over the three DBs.
- The route reads the whole DB and answers on `siemens/site01/<PLC>/PN/<Kind>/raw`.
- The decode action hands the answer to the `S7PerfDecode` Python script, which publishes one decoded message per read.
- The store route turns each decoded message into one `plc_ingest()` call in TimescaleDB; the UNS action publishes the newest values as retained leaves under `acme/site01/Automation/<PLC>/PN/`.

**The verdicts**
- The route polls the record counter `Seq` every 5 s; the scan action turns a frozen counter into `CpuScanning` false.
- The liveness action judges each path by the age of its last good read or heartbeat.
- Every change of a verdict also goes to the historian.

**The health loop**
- The route polls `Life` every second; the echo action writes it straight back through the route.
- The PLC moves `Life` on only when its own value returns, counts a loss after 5 s and counts a wrong value as `BadEcho`.

## Included notebooks

- `siemens-s7-plc-health-s7-300.lotnb`, for an S7-300 or S7-400 read over PN: the decoder, the S7 route, the store route, six actions and the fleet panel. Its last section adds a second path, MPI through an Ethernet gateway.
- `siemens-s7-plc-health-s7-1500.lotnb`, for an S7-1500 read over PN: the same decoder and store route, its route and six actions. **An S7-1200** uses this notebook with three changes: the route's `CPU_TYPE` is `"S71200"`, its `PLCS` entry has `"family": "s7-1200"` and its own model, and the `Uns` action leaves out the OB121 and OB122 leaves.
- `siemens-s7-plc-health-simulator.lotnb`, for running with no PLC: both example PLCs simulated, answering the routes' read topics, with STOP and RUN from a topic. Deploy a family notebook **without its Route cell** when you use it.

The decoder, the store route and the fleet panel are the same in both family notebooks, so the two run side by side on one broker. Each notebook also documents a Rule that keeps clients off the raw plane; it is not a cell, because Community refuses Rules: they need a Growth or Enterprise licence.
**Verified on 2.22.0:**
every cell of the three notebooks deployed on fresh brokers, 57 cells, 67 checks passed, no runtime error in the broker log. The family notebooks ran their real S7 routes against two mock PLCs that speak S7, with a real TimescaleDB behind the store route and Grafana on the historian. The checks cover whole-ring reads and the read contract, both forms of error-OB start information, the diagnostic buffer with Siemens' texts, the health loop stopped and fed a wrong value, STOP and RUN, the PLC's identity per family, a firmware update with its change record, the PLC gone, the second path read byte-identical over both paths, a fourth connector refused, the licence use of each notebook, and the simulator path into the UNS and the historian.

## Prerequisites

- Coreflux broker **2.22 or newer**: the actions publish retained leaves with `PUBLISH … RETAIN` and read JSON from a Python return value, which 2.14 cannot.
- **Licence:** each notebook fits the Community tier alone, and so do both family notebooks together. Measured on 2.22.0 Community: either family notebook alone uses 2 connectors of 3 and 13 actions of 24; both together 3 connectors and 23 actions; the S7-300 with its second path 3 connectors and 17 actions alone; a family notebook without its route plus the simulator 1 connector and 13 actions. A second PLC of either family is one more connector, beyond Community.
- **The kit's blocks in the CPU:** DB880 `DB_PerfMon`, DB881 `DB_PerfDiag` and DB882 `DB_PerfHealth`, and on an S7-1500 or S7-1200 the identity read, FB888 `FB_PerfIdentity` with its instance DB888, from the template's TIA external source for the family, `health_kit.scl`, with its guide; both are in the template's GitHub folder. On an S7-1500 or S7-1200: PUT/GET allowed, which is hardware configuration, and optimized block access off on the three DBs. In TIA V19 or newer with S7-1500 firmware V3.1 or newer (S7-1200: V4.7 or newer, and the G2), also access control disabled, or the user Anonymous given a role with an access-level runtime right: a new project starts at No access, which refuses PUT/GET.
- **A TimescaleDB** 2.11 or newer on PostgreSQL 16 or newer, with the template's SQL applied, from its GitHub folder: the schema, the fleet functions, Siemens' texts and two roles, `uns_writer` for the store route, which can only insert, and `grafana_reader`, which can only read. Without it the UNS still works and the store route logs that it cannot connect.
- **Environment and secret on the broker**, entered in the Hub under System Config, ENV and Secrets: `TIMESCALE_HOST`, `TIMESCALE_DB` and `TIMESCALE_USER` as ENV, `TIMESCALE_PASSWORD` as a SECRET.
- **The secret-store key pinned:** `COREFLUX_SECRET_KEY`, base64 of 32 random bytes, set on the broker container before you enter the secret. Unpinned, the key is derived from the machine and a restore onto other hardware cannot read the secret.
- **Anonymous login off.** Routes publish under an empty user name, which is also what an anonymous client presents, so the documented Rule is only sound with anonymous login off.
- The broker on the network of the PLCs, port 102. S7 has no authentication.

## Topic and data dictionary

**Raw plane**
- `siemens/site01/<PLC>/PN/<Kind>/read`: `go`, one whole-DB read; `<Kind>` is `PerfMon`, `PerfDiag` or `PerfHealth`.
- `siemens/site01/<PLC>/PN/<Kind>/raw`: the connector's answer, `{"success":true,"count":2058,"data":{"value_0":131140,…}}`.
- `siemens/site01/<PLC>/PN/<Kind>/decoded`: one JSON message per read for the historian.
- `siemens/site01/<PLC>/PN/Transition/decoded`: one message per change of a verdict.
- `siemens/site01/<PLC>/PN/PerfMon/Seq`, `…/PerfHealth/Life` and `…/PerfHealth/Echo/set`: the heartbeat and the health loop.
**UNS leaves**
All under `acme/site01/Automation/<PLC>/PN/`, retained, each the five-key envelope of `value`, `timestamp`, `datatype`, `status` and `units`:
- `CycleMin`, `CycleAvg`, `CycleMax`: ms, the newest one-second record.
- `CycleMin60s`, `CycleAvg60s`, `CycleMax60s`: ms, the 60 s up to the newest record, so a spike between two reads is kept.
- `CommLoad`: %, from `RT_INFO` on an S7-1500; -1 with status Bad on an S7-300 or S7-1200, which have none.
- `OB80Events`, `OB82Events`, `OB86Events`; on an S7-1200 and S7-1500 `OB83Events`; on an S7-1500 `OB121Events`, `OB122Events`: calls since the boot.
- `LastFault`: the newest error-OB call in words. `LastDiagEvent`, S7-300 only: the newest buffer entry with Siemens' text.
- `Leds`: the CPU's LEDs as it reports them, one text, for example `SF off, RUN green, STOP off, FRCE off, BF1 off, BF2 off` on an S7-300 or `RUN green, STOP off, ERROR off, MAINT off` on an S7-1200 or S7-1500. A state is `off`, a colour, `<colour> flashing`, `alternating` or `unknown`.
- `BootTime`, `ReadDuration` in ms, `ClockSkew` in s.
- `CpuScanning`: false once `Seq` has not moved for 10 s.
- `Health`: `ok`, `stalled`, `corrupt` for 300 s after a wrong echo, `unknown` while the CPU is not scanning.
- `DeviceStatus`: `online` up to 20 s since the last good read or heartbeat, `stale` up to 90 s, `offline` beyond.
- `_asset`: the PLC's identity with the nameplate's keys, the route, the endpoint and every leaf with its units and cadence.
- `_nameplate`, one per PLC at `acme/site01/Automation/<PLC>/_nameplate`: `schemaVersion`, `deviceTag`, `deviceSimulated`, `manufacturerName`, `manufacturerProductDesignation`, `manufacturerProductFamily`, `manufacturerProductArticleNumber`, `deviceFirmwareVersion` and `timestamp`. No serial number and nothing that locates the PLC, so it is what a bridge to a public broker may carry.
**Where each nameplate value comes from**
- S7-300: the order number and the firmware are live, read from the system status list; the model is live, the CPU's module type name; the maker is derived from the order number, because a CPU 315 refuses to name it.
- S7-1500 and S7-1200: the maker, the order number and the firmware are live, the CPU's I&M0 data read with `Get_IM_Data`; the model is derived from the order number, because I&M0 has no name field.
- Every family: the family and whether the CPU is a simulator are configured in `PLCS`. Derived means looked up in the decoder's `ORDER_TABLE`. A value the CPU has not reported is null.
**Simulator**
- `siemens/site01/_sim/<PLC>/mode`: publish `STOP` or `RUN`, retained.

## Quick start

**A] Without a PLC**
1. On a broker 2.22 or newer, open `siemens-s7-plc-health-s7-300.lotnb` or the S7-1500 one, and run every cell except the **Route** cell and the **Rules**.
2. Run `siemens-s7-plc-health-simulator.lotnb`.
3. Subscribe to `acme/site01/Automation/#`. Within 30 s the leaves fill.
4. Publish `STOP` with the retain flag to `siemens/site01/_sim/PLC01/mode`: `CpuScanning` turns false and `Health` unknown, while `DeviceStatus` stays online. Publish `RUN`: a new `BootTime`.

**B] With your PLC**
1. Put the kit's blocks into the CPU with the family's guide, and check the first read the guide describes.
2. Apply the template's SQL to your TimescaleDB, and set the ENV and the SECRET on the broker.
3. In the family notebook, put your CPU's address into the Route cell, and your `plc_id` into `PLCS` in the decoder cell. The PLC registers itself in the historian from there.
4. Run the cells in order: Python, Route, Storage, Actions. With a Growth or Enterprise licence, create your accounts and add the documented Rule.
5. Follow "How to verify" at the end of the notebook: decoded reads without an error, the leaves, a STOP seen within 11 to 19 s on a real CPU.

## How it works

**The read contract**
A whole-DB read spans many CPU cycles while the ring moves on. The header comes first, so everything in it is older than the records. A record is accepted only when its number is not newer than the header's, it sits in the slot its number belongs to, it is not about to be overwritten during the read, and its stamp is a date. Everything else is counted by reason. The kit keeps the ring over a warm restart, and the same rules refuse the previous boot's records. Decoding is stateless and the database dedupes, so a broker restart is safe.

**The PLC's identity**
After every start the kit reads the CPU's identity into `DB_PerfDiag`, and every read of that DB brings it to the broker once the kit has finished reading it. The UNS action keeps the newest; the liveness action publishes `_nameplate` and `_asset` with it once a minute. After a broker start nothing is published until the identity has been read again, so a document of nulls never replaces the real one. In the historian, `plc_identity_change` gets one row per changed value, filed under the start of the CPU it was first seen in, and is kept forever; `plc_identity` gives each PLC's newest identity and `firmware_since`, the start at which it first ran its current firmware. A firmware update always restarts the CPU, so it leaves a clean record of when it happened.

**Facts and evidence**
`plc_ingest()` stores every record once and, per path, when it first arrived and its content hash: two paths can be compared byte for byte, and no roll-up counts a record twice.

**STOP from outside**
In STOP the DBs stay readable and frozen. A record counter that stands still while the route still answers means the CPU is not scanning, and the network is fine. The values the program writes are then the last ones of RUN and are not shown as current. `Leds` then shows only RUN and STOP, derived from the frozen counter, and `unknown` for every other LED, with the status `Uncertain`.

**Two forms of start information**
In a project migrated from an S7-300, some error OBs of an S7-1500 keep the classic start information. The kit records both forms in the same slot and marks the classic one with bit 7 of the event class; the decoder and the database read each in Siemens' own words.

**The second path, S7-300 only**
An S7-300 can be read over PN and, at the same time, over MPI through an Ethernet gateway. Each path has its own `DeviceStatus` and its own health loop, which locates a fault: MPI down with PN up is the gateway or the MPI bus; PN down with MPI up is the PN port or its switch; both down is power, the shared network or the broker's side; a frozen counter on a path that answers is the CPU itself. The S7-300 notebook's last section adds it in three steps: two lines in the decoder's `PLCS`, and one route. It is a third connector: it fits Community alone, but not next to the S7-1500 notebook.

## Measured on real CPUs

**S7-300, a CPU 315-2 PN/DP running only these blocks**
- A whole `DB_PerfMon` of 8,232 bytes reads in 1.5 s over MPI at 187.5 kbit/s through an ACCON-NetLink, and in 0.3 s over PN, with a 240-byte PDU.
- Both paths delivered the same bytes: no record differed in two runs.
- With the blocks the CPU ran about 2,080 cycles a second, 0.48 ms on average. A loaded CPU serves communication between its other work, so measure on yours.

**S7-1500, a CPU 1511-1 PN, firmware V2.6, inside an existing program**
- The kit goes in without touching the program: its own program-cycle and startup OBs, and one call at the end of each error OB.
- A whole `DB_PerfMon` reads in about 0.02 s over PN with a 480-byte PDU.
- The program's unwired I/O called OB122 about 1,900 times a second; the kit counted all of them, over 56 million in eight hours, at about 0.1 ms a call.
- STOPs from TIA, the mode switch, the web server and a pulled module were all reported as not scanning 11 to 19 s after the event, with the DBs still readable; RUN within 5 s.
- On an ET 200MP station, a pulled cable gave OB86 failure and return and a pulled module gave OB83, each recorded within 5 ms of the diagnostic buffer's entry. A module pulled from the CPU's own rack in RUN stops the CPU with no error OB: the kit sees only the restart.
- A *Software (all)* download reinitializes the kit's DBs, so the restart count starts again at 1.
- With NTP the records' stamps are within 0.05 s of the broker's clock.
- The program cannot read the diagnostic buffer on this family, and this CPU refuses it to an outside S7 reader too: the error-OB records take its place.

**Simulated CPUs, in S7-PLCSIM Advanced V8.0 Upd1 with TIA Portal V21 Upd3**
- A CPU 1516-3 PN/DP, firmware V4.1: read whole, a power cycle and STOP and RUN seen, no record lost.
- A CPU 1214C G2, firmware V4.1: read whole every 10 s for hours with no read error and no record missing. Not yet run on a first-generation S7-1200.
- A firmware change on the 1516: its firmware set in TIA from V4.1 to V3.1 and back to V4.1, each a download and a start. The record of identity changes got exactly one firmware row per change, the old value right, each under the start it was read in. PLCSIM Advanced builds the simulated CPU anew for each firmware, so this shows that the record follows the value the CPU reports; on hardware the same rows come from a firmware update.

**The identity, on all four CPUs**
- Each CPU read its own identity with the kit: the CPU 315-2 PN/DP its module type name, SZL `0x011C` index 7, read by `RDSYSST` inside the program; the CPU 1511-1 PN with firmware V2.6 and the simulated 1516-3 PN/DP and 1214C G2 with firmware V4.1 their I&M0 data with `Get_IM_Data`, status 0 and maker id 42, Siemens.

**Known limits**
- Not yet exercised on a real CPU: the records of OB80, OB82 and OB121, and the module states. The meanings of Siemens' codes are reproduced from Siemens' manuals, not all confirmed on a CPU.
- The ring holds 120 s. A broker that is away for longer loses the records in between: on our bench a 60 s broker stop cost 37 records, because its restart and reconnect took about 2.6 minutes.
- The program reads the LEDs, so they are current only while the CPU scans.
- A firmware update on real hardware has not been recorded yet: the change record was played on the simulated 1516 and on the mock PLCs.
- The identity read's instance DB, `IDB_PerfIdentity`, has been generated from the source in TIA V15.1 Upd8 (the CPU 1511-1 PN) and TIA V21 (the simulated 1516). If a TIA refuses it, the guide says how to let TIA make it.

**Build it with us**
The template is open and so is its list of what we have not covered: a CPU or firmware we have not measured, an error OB not yet seen on a real CPU, another family. If you have one on your bench, tell us what it reports. The contribution rules are in the template's GitHub folder.

## Production readiness

- Run the broker on the OT network and never route port 102 from an office network: S7 has no authentication.
- With a Growth or Enterprise licence, create the accounts and the documented Rule before any client connects. On Community there is no topic fence: give applications no broker account they do not need.
- One PLC per family fits Community; more PLCs need a licence with more connectors.
- Records are stamped by the CPU: give the CPU a correct clock, ideally from NTP, and watch `ClockSkew`. It is the clock alone: the kit stamps its clock every cycle, and the broker sets that stamp between the moment it asked and the moment the answer came.
- An error OB that is called all the time costs about 0.1 ms per call on a CPU 1511; in a healthy program the cost is not measurable.
- Back up the broker's volume and the database, and keep `COREFLUX_SECRET_KEY` in your password manager.

## How to customize

- **Your PLC:** the address, rack and slot in the Route cell; the DB numbers if you chose others; in `PLCS` the `plc_id`, model, order number and endpoint. If you run both family notebooks, keep their decoder cells equal.
- **Your CPU model:** add its order number to `ORDER_TABLE` in the decoder, with its maker and model as the maker writes it; until then the nameplate's derived value stays null.
- **Your UNS root:** replace `acme/site01` everywhere, and `siemens/site01` for the raw plane.
- **More PLCs:** per PLC one route per path, the six actions with the PLC key changed in their topics and in the trailing argument of each Python call, and one entry in `PLCS`. The decoder and the store route are shared.
- **Another reading interval:** change the read tick and `read_s` in `PLCS` together, and keep a read of the ring well inside its 120 s.

## Security notes

- Publishing on `siemens/#` writes into the PLC or makes the route read. The documented Rule `S7RawPlanePublish`, for Growth or Enterprise, admits only root and the broker's own identity. On Community a forged message can write only the one echo byte, which the health loop then reports as corrupt, or cause a read.
- The database password is a broker SECRET, never in a notebook.
- `uns_writer` can only insert, so a stolen broker credential cannot rewrite the history; `grafana_reader` can only read.

## Field notes

- **PUT/GET is hardware configuration on an S7-1500:** a download in RUN does not load it, and every read is refused until the hardware is downloaded, which stops the CPU.
- **A startup OB created as a program-cycle OB runs every cycle,** and nothing warns: the restart count ran to 32,767.
- **TIA Portal V15.1 reads an external source with LF line endings as STL.** Keep the sources CRLF.
- **Access control refuses PUT/GET in a new project:** in TIA V19 or newer with S7-1500 firmware V3.1 or newer (S7-1200: V4.7 or newer, and the G2), a partner without a password gets the runtime rights of the user Anonymous, and a new project starts at No access. Disable access control, or give Anonymous a role with an access-level runtime right.
- **A new TIA project for a simulated CPU needs the project property Protection → Support simulation during block compilation,** or the download stops at the first block with "… cannot be simulated". Seen on the simulated 1516, firmware V3.1 and V4.1.
- **Siemens' texts and meanings are reproduced from the manuals, with their source per row, and not all are confirmed on a CPU yet.** On the S7-1500 three error OBs have been seen on a real CPU so far: OB122 with classic start information, OB83 and OB86 with S7-1500 start information. A code whose description does not match what your CPU did is a finding: corrections are welcome as a pull request in the template's GitHub repository.

&nbsp;
