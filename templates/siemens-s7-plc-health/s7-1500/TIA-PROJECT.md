# Add the kit to an S7-1500 project

Step by step, from the CPU's settings to the first read. **Works with** S7-1500 CPUs in TIA Portal V15.1 or newer, STEP 7
Professional (STEP 7 Basic does not cover the S7-1500), and no licence: the kit uses only PUT/GET and standard
instructions. Where it has run, what was measured and why each step is as it is: [TIA-PROJECT-NOTES.md](TIA-PROJECT-NOTES.md).
To update or remove the kit: [UPDATE-AND-REMOVAL.md](../UPDATE-AND-REMOVAL.md).

The kit goes into **a program that already exists** without touching its code: it brings its own program-cycle OB and
startup OB (your OB1 and OB100 stay as they are), adds one call at the end of each error OB, and writes only its own DBs.

The addresses below are examples: use your own.

## The blocks at a glance

| Number | Block | Where it comes from | Called from |
|---|---|---|---|
| **OB880** | `OB_PerfMon`, program cycle | **you create it**, step 6 | the CPU, every cycle, after OB1 |
| **OB884** | `OB_PerfBoot`, startup | **you create it**, step 6 | the CPU, at each STOP to RUN |
| **880** | `FC_PerfMon` and `DB_PerfMon` | `plc/health_kit.scl` | `OB_PerfMon` (OB880) |
| 881 | `FC_PerfDiag` and `DB_PerfDiag` | `plc/health_kit.scl` | `FC_PerfMon` |
| 882 | `FC_PerfHealth` and `DB_PerfHealth` | `plc/health_kit.scl` | `FC_PerfMon` |
| 883 | `FC_PerfStamp` | `plc/health_kit.scl` | the other FCs |
| 884 | `FC_PerfBoot` | `plc/health_kit.scl` | `OB_PerfBoot` (OB884) |
| 885 | `FC_PerfFault` | `plc/health_kit.scl` | **OB80, OB82, OB83, OB86, OB121, OB122** with S7-1500 start information, the ones your project has |
| 887 | `FC_PerfFaultClassic` | `plc/health_kit.scl` | the same OBs where they have **classic** (S7-300/400 style) start information, step 7 |
| 888 | `FB_PerfIdentity` and its instance DB `IDB_PerfIdentity` | `plc/health_kit.scl` | `FC_PerfDiag` |

`plc/health_kit.scl` generates every block in the table except the two OBs, which you create in step 6. A DB has the
number of the FC that writes it, an OB the number of the FC it calls.

## 1. Start from the right project

- **Work in the project the CPU runs.** If you do not have it, use *Online → Upload device as new station* first.
- **Archive the project** (*Project → Archive*): it is your way back.
- Check that *Online & diagnostics → General* shows the CPU's firmware and that your TIA supports it.

A download replaces what is in the CPU: blocks that are in the CPU but not in the project are deleted. Step 2 changes the
hardware configuration, and **a hardware download stops the CPU**: choose the moment.

**No physical CPU? A simulated one works:** S7-PLCSIM Advanced runs the kit like the hardware and is read the same way
over the network. One project setting is needed first, before any compile:

1. In the project tree, right-click the **project itself** (the top node) *→ Properties*, tab **Protection**.
2. Under *Support for simulation and virtual PLCs*, tick **Support simulation during block compilation**. OK.
3. If blocks were compiled before: *Compile → Software (rebuild all blocks)*, every block, not only the changed ones.

Without it the download to the simulator stops at the first block, "… cannot be simulated", and each block's own
*Can be simulated with SIMATIC S7-PLCSIM* is greyed out: it follows the project. A new project has it off.

## 2. Allow the reads

The reader reads and writes the kit's DBs over PUT/GET (S7 communication, port 102). Three settings allow it.

**2.1 The address.** *Device view → the CPU → Properties → General → PROFINET interface [X1] → Ethernet addresses*: the
CPU's address, e.g. `192.168.1.20` / `255.255.255.0`.

**2.2 PUT/GET.** *Properties → General → Protection & Security → Connection mechanisms*: tick **Permit access with
PUT/GET communication from remote partner**.

**2.3 The access level.** Where it is set depends on your TIA version and the CPU's firmware. Look at *Properties →
General → Protection & Security*:

- **It has *Access control*** (TIA V19 or newer, CPU firmware V3.1 or newer). New projects start with *No access*, which
  refuses every PUT/GET read. Choose one:
  - **a) No access control:** *Access control → Disable access control*. Every partner then has full access.
  - **b) Access control on:** the reader logs in as no one, so it gets the rights of the user **Anonymous**.
    1. *Project tree → Security settings → Users and roles → Roles*: add a role, e.g. `PLC reader`.
    2. Below the roles, tab *Runtime rights*: in *Function rights categories* select *Runtime rights →* your CPU, and tick
       **Full access** in the *Access level* group (lower levels untested). The kit writes one byte per reading path, the
       health loop's echo.
    3. Tab *Users*: enable the user **Anonymous** and assign it the role.
- **It has *Access level*** (TIA V18 or older, or CPU firmware below V3.1): select any level except **No access
  (complete protection)**. The reader uses no password.

**2.4 Download the hardware configuration.** Download it now (*Download to device → Hardware configuration*, the CPU goes
to STOP), or together with the software in step 8.

> **Important: PUT/GET and the access level are part of the hardware configuration.** A download of the program alone, as
> done while the CPU runs, does not load them: download *Hardware configuration* too, which stops the CPU. Until then every
> read is refused, and the reader reports an error ending in `81 04`.

PUT/GET has no authentication: whoever reaches port 102 can read and write. Keep the reader on the machine network, never
on an office or public one.

Before you go on, note *Properties → Cycle → Maximum cycle time* and the cycle times in *Online & diagnostics → Cycle
time*, to compare in step 9, and check that *Online & diagnostics → Connection information* has one free connection per
reading path.

## 3. Set the clock

The kit stamps every record with the CPU's clock, in UTC. **A CPU that was never set counts from 2012.**

1. Once: *Online & diagnostics → Functions → Set time*, *Take from PG/PC*.
2. To keep it right: *Properties → Time of day → Time synchronization*, NTP, with a time server on the machine network
   that the CPU reaches.

The CPU's time zone does not matter: the kit stamps UTC.

## 4. Import the code

1. *External source files → Add new external file →* `plc/health_kit.scl`.
2. Right-click it, *Generate blocks from source.*
3. Read the result in the *Info* tab. Any error: stop, and **read the first error, at the top of the list.** The rest
   usually follow from it.

Before generating, check that *Program blocks* has no block whose name starts with `FC_Perf`, `FB_Perf`, `DB_Perf`,
`IDB_Perf`, `OB_Perf` or `typPerf`: a block of the same name would be replaced. The source names no block numbers, so it
cannot overwrite a block of yours by number.

**Keep the file's Windows line endings (CRLF).** If you edit it, use an editor that keeps them: TIA V15.1 reads the code of
a file saved with Unix line endings (LF) as STL and fails on its first statement.

**If TIA refuses `IDB_PerfIdentity`**, let TIA make it: *Add new block → Data block*, **Type** `FB_PerfIdentity`, name
`IDB_PerfIdentity`, number 888. Then open the source in an editor that keeps CRLF, delete the part from
`DATA_BLOCK "IDB_PerfIdentity"` to its `END_DATA_BLOCK`, and generate again.

## 5. Set the block numbers and the DB attributes

TIA gives each generated block the next free number. Set each one from *The blocks at a glance*, **`IDB_PerfIdentity`
included (888)**: on each block, *Properties → General → Numbering → Manual*. Check the `880` range is free first. The
broker reads the DBs by number: if you pick other numbers, use them in the route too.
The four types, `typPerfRecord`, `typPerfHealthSlot`, `typPerfClock` and `typPerfFaultSlot`, are under *PLC data types*
and have no number.

Then each DB's *Properties → Attributes*:

| Attribute | `DB_PerfMon` | `DB_PerfDiag` | `DB_PerfHealth` |
|---|---|---|---|
| *Optimized block access* | **off** | **off** | **off** |
| *Only store in load memory* | off | off | off |
| *Data block write-protected in the device* | off | off | off |
| *Retain* (in the DB editor, for the whole block) | **on** | **on** | **on** |

The source already sets these: check they held. Leave `IDB_PerfIdentity` as TIA makes it: optimized access on, not
retained. After the compile, check *Program info → Resources → Retentive memory* has room for the three DBs, about 8.7 KB.

## 6. Create the kit's two OBs

*Program blocks → Add new block → Organization block*, language **SCL**, number *manual*. Each holds one line:

| Type | Name | Number | The line |
|---|---|---|---|
| *Program cycle* | `OB_PerfMon` | **880** | `"FC_PerfMon"(CpuHwId := "Local~Common");` |
| *Startup* | `OB_PerfBoot` | **884** | `"FC_PerfBoot"();` |

> **Important: the two OBs are of different types,** and the type cannot be changed later. If `OB_PerfBoot` is created as
> *Program cycle*, delete it and create it again as *Startup*, then set `DB_PerfMon.RestartCount` back to 0 in a watch table.

Put a comment above each line for whoever opens the OB later: `// Performance Monitor: the kit's cycle measurement,
records, health loop and diagnostics` and `// Performance Boot Log: keeps the previous boot's counters, stamps this boot`.

**`Local~Common`** is the CPU's own hardware identifier: *PLC tags → Show all tags → System constants*, the constant of the
CPU of type `Hw_SubModule`. If yours has another name, use it in the OB880 line.

## 7. One call in each error OB

**The CPU runs these OBs itself, on their event. Never call one.** Each error OB **your project already has** gets the kit's call **at its end**. Your own code and the OB's reaction stay as they are.

### 7.1 Review the OBs first

> **Important: look at every error OB before adding anything.** How an error OB was made is its author's decision, and it can differ from OB to OB in one project. Two things decide which call fits, and a call of the wrong form does not compile.

Open OB80, OB82, OB83, OB86, OB121 and OB122, as far as the project has them, and note for each:

| Look at | What you find | Meaning |
|---|---|---|
| The block interface | an **Input** section with `Fault_ID`, `LADDR`, `Event_Class`, `BlockNr`… | **S7-1500 start information**: an OB created in TIA for an S7-1500 |
|  | a **Temp** section with `OB82_EV_CLASS`, `OB82_FLT_ID`, `OB82_MDL_ADDR`… | **classic start information**: an OB that came from an S7-300/400 project, usually by migration |
| The language, in the block's *Properties → General* | LAD, FBD, SCL or STL | which form of the call the OB accepts |

Then take the call from this table:

| Start information | Language of the OB | The function | The call |
|---|---|---|---|
| S7-1500 | SCL | `FC_PerfFault` | paste the OB's SCL call from 7.2 at the end |
| S7-1500 | LAD or FBD | `FC_PerfFault` | add a network at the end, *Insert SCL network*, and paste the same SCL call. Or, as a box: drag `FC_PerfFault` in and fill all eleven inputs from the table in 7.5 |
| classic | STL | `FC_PerfFaultClassic` | add a network at the end and paste the OB's STL call from 7.3. An STL OB accepts neither a LAD nor an SCL network |
| classic | LAD, FBD or SCL | `FC_PerfFaultClassic` | an SCL network at the end with the OB's SCL call from 7.4 |

**One project can need both forms,** OB by OB: a project migrated from an S7-300 often has both. The reader tells them apart by itself. Use one call per OB: two calls in one OB count every event twice.

**Starting a new project, or adding an error OB the project lacks:** create it in TIA for the S7-1500, in **SCL** (or LAD with an SCL network), and paste the call from 7.2. Do not convert a classic OB: leave the author's OB as it is and use the classic call.

**Every input must be given a value, in every language, or the call does not compile.** An FC keeps no values of its own, so TIA accepts no open input. The calls below are complete: copy them whole. A literal `0` or `16#0` is accepted on every input, in LAD, SCL and STL alike.

### 7.2 S7-1500 start information: the SCL calls

```
// OB80, time error. Performance Diagnostic: count this call and keep its start information
"FC_PerfFault"(OB_Nr := 80, EvClass := 0, FaultId := #Fault_ID, Laddr := 0, IoState := 0, Channel := 0,
               CsgOB := #Csg_OBnr, CsgPrio := #Csg_Prio, BlockNr := 0, BlockType := 0, Area := 0);

// OB82, diagnostic error. Performance Diagnostic: count this call and keep its start information
"FC_PerfFault"(OB_Nr := 82, EvClass := 0, FaultId := 0, Laddr := #LADDR, IoState := #IO_state, Channel := #Channel,
               CsgOB := 0, CsgPrio := 0, BlockNr := 0, BlockType := 0, Area := 0);

// OB83, pull or plug. Performance Diagnostic: count this call and keep its start information
"FC_PerfFault"(OB_Nr := 83, EvClass := #Event_Class, FaultId := #Fault_ID, Laddr := #LADDR, IoState := 0, Channel := 0,
               CsgOB := 0, CsgPrio := 0, BlockNr := 0, BlockType := 0, Area := 0);

// OB86, rack or station failure. Performance Diagnostic: count this call and keep its start information
"FC_PerfFault"(OB_Nr := 86, EvClass := #Event_Class, FaultId := #Fault_ID, Laddr := #LADDR, IoState := 0, Channel := 0,
               CsgOB := 0, CsgPrio := 0, BlockNr := 0, BlockType := 0, Area := 0);

// OB121, programming error. Performance Diagnostic: count this call and keep its start information
"FC_PerfFault"(OB_Nr := 121, EvClass := 0, FaultId := #Fault_ID, Laddr := 0, IoState := 0, Channel := 0,
               CsgOB := 0, CsgPrio := 0, BlockNr := #BlockNr, BlockType := #BlockType, Area := #Area);

// OB122, I/O access error. Performance Diagnostic: count this call and keep its start information
"FC_PerfFault"(OB_Nr := 122, EvClass := 0, FaultId := #Fault_ID, Laddr := 0, IoState := 0, Channel := 0,
               CsgOB := 0, CsgPrio := 0, BlockNr := #BlockNr, BlockType := #BlockType, Area := #Area);
```

### 7.3 Classic start information, STL: the calls

`FC_PerfFaultClassic` takes the classic start information **as it lies in the OB's Temp section**: each input is named after its byte and has the type of the tag found there, so the call needs no conversion and no tag of your own. `ModAddr` is the module address where the OB declares it as an `Int` (as a migration does), `Word6` where it is a `Word`; give the other one `0`. An OB that names a tag differently in your version: wire the tag at that byte.

```
// OB80, time error. Performance Diagnostic: count this call and keep its start information
      CALL "FC_PerfFaultClassic"
         OB_Nr      := 80
         EvClass    := #OB80_EV_CLASS
         FaultId    := #OB80_FLT_ID
         Byte4      := 16#0
         Byte5      := 16#0
         ModAddr    := 0
         Word6      := #OB80_ERROR_INFO
         Word8      := %LW8
         Word10     := %LW10

// OB82, diagnostic interrupt. Performance Diagnostic: count this call and keep its start information
      CALL "FC_PerfFaultClassic"
         OB_Nr      := 82
         EvClass    := #OB82_EV_CLASS
         FaultId    := #OB82_FLT_ID
         Byte4      := 16#0
         Byte5      := #OB82_IO_FLAG
         ModAddr    := #OB82_MDL_ADDR
         Word6      := 16#0
         Word8      := %LW8
         Word10     := %LW10

// OB83, insert or remove. Performance Diagnostic: count this call and keep its start information
      CALL "FC_PerfFaultClassic"
         OB_Nr      := 83
         EvClass    := #OB83_EV_CLASS
         FaultId    := #OB83_FLT_ID
         Byte4      := 16#0
         Byte5      := #OB83_MDL_TD
         ModAddr    := 0
         Word6      := #OB83_MDL_ADDR
         Word8      := #OB83_RACK_NUM
         Word10     := #OB83_MDL_TYPE

// OB86, rack or station failure. Performance Diagnostic: count this call and keep its start information
      CALL "FC_PerfFaultClassic"
         OB_Nr      := 86
         EvClass    := #OB86_EV_CLASS
         FaultId    := #OB86_FLT_ID
         Byte4      := 16#0
         Byte5      := 16#0
         ModAddr    := #OB86_MDL_ADDR
         Word6      := 16#0
         Word8      := %LW8
         Word10     := %LW10

// OB121, programming error. Performance Diagnostic: count this call and keep its start information
      CALL "FC_PerfFaultClassic"
         OB_Nr      := 121
         EvClass    := #OB121_EV_CLASS
         FaultId    := #OB121_SW_FLT
         Byte4      := #OB121_BLK_TYPE
         Byte5      := #OB121_RESERVED_1
         ModAddr    := 0
         Word6      := #OB121_FLT_REG
         Word8      := #OB121_BLK_NUM
         Word10     := 16#0

// OB122, I/O access error. Performance Diagnostic: count this call and keep its start information
      CALL "FC_PerfFaultClassic"
         OB_Nr      := 122
         EvClass    := #OB122_EV_CLASS
         FaultId    := #OB122_SW_FLT
         Byte4      := #OB122_BLK_TYPE
         Byte5      := #OB122_MEM_AREA
         ModAddr    := 0
         Word6      := #OB122_MEM_ADDR
         Word8      := #OB122_BLK_NUM
         Word10     := 16#0
```

> **`%LW8` and `%LW10`** name bytes 8 to 11 of the OB's own start information. TIA compiles these calls with one warning per
> address, "The address is not occupied by a tag": expected. If TIA refuses them, put `16#0` on `Word8` and `Word10`.

`Word10` gets `16#0` in OB121 and OB122: their `PRG_ADDR` has no room in the slot.

### 7.4 Classic start information in a LAD, FBD or SCL OB: the SCL calls

An SCL network at the end of the OB, with the same inputs. An SCL network cannot name the bytes 8 to 11 of OB80, OB82 and OB86 as one tag, so those calls give `16#0` on `Word8` and `Word10`, and record what the STL call does without the bytes the note above lists.

```
// OB80, time error. Performance Diagnostic: count this call and keep its start information
"FC_PerfFaultClassic"(OB_Nr := 80, EvClass := #OB80_EV_CLASS, FaultId := #OB80_FLT_ID, Byte4 := 16#0, Byte5 := 16#0,
                      ModAddr := 0, Word6 := #OB80_ERROR_INFO, Word8 := 16#0, Word10 := 16#0);

// OB82, diagnostic interrupt. Performance Diagnostic: count this call and keep its start information
"FC_PerfFaultClassic"(OB_Nr := 82, EvClass := #OB82_EV_CLASS, FaultId := #OB82_FLT_ID, Byte4 := 16#0, Byte5 := #OB82_IO_FLAG,
                      ModAddr := #OB82_MDL_ADDR, Word6 := 16#0, Word8 := 16#0, Word10 := 16#0);

// OB83, insert or remove. Performance Diagnostic: count this call and keep its start information
"FC_PerfFaultClassic"(OB_Nr := 83, EvClass := #OB83_EV_CLASS, FaultId := #OB83_FLT_ID, Byte4 := 16#0, Byte5 := #OB83_MDL_TD,
                      ModAddr := 0, Word6 := #OB83_MDL_ADDR, Word8 := #OB83_RACK_NUM, Word10 := #OB83_MDL_TYPE);

// OB86, rack or station failure. Performance Diagnostic: count this call and keep its start information
"FC_PerfFaultClassic"(OB_Nr := 86, EvClass := #OB86_EV_CLASS, FaultId := #OB86_FLT_ID, Byte4 := 16#0, Byte5 := 16#0,
                      ModAddr := #OB86_MDL_ADDR, Word6 := 16#0, Word8 := 16#0, Word10 := 16#0);

// OB121, programming error. Performance Diagnostic: count this call and keep its start information
"FC_PerfFaultClassic"(OB_Nr := 121, EvClass := #OB121_EV_CLASS, FaultId := #OB121_SW_FLT, Byte4 := #OB121_BLK_TYPE,
                      Byte5 := #OB121_RESERVED_1, ModAddr := 0, Word6 := #OB121_FLT_REG, Word8 := #OB121_BLK_NUM, Word10 := 16#0);

// OB122, I/O access error. Performance Diagnostic: count this call and keep its start information
"FC_PerfFaultClassic"(OB_Nr := 122, EvClass := #OB122_EV_CLASS, FaultId := #OB122_SW_FLT, Byte4 := #OB122_BLK_TYPE,
                      Byte5 := #OB122_MEM_AREA, ModAddr := 0, Word6 := #OB122_MEM_ADDR, Word8 := #OB122_BLK_NUM, Word10 := 16#0);
```

### 7.5 The inputs, for a LAD or FBD box

S7-1500 start information, `FC_PerfFault`; bold is the OB's own tag, everything else the constant `0`:

| Input | OB80 | OB82 | OB83 | OB86 | OB121 | OB122 |
|---|---|---|---|---|---|---|
| `OB_Nr` | `80` | `82` | `83` | `86` | `121` | `122` |
| `EvClass` | `0` | `0` | **`#Event_Class`** | **`#Event_Class`** | `0` | `0` |
| `FaultId` | **`#Fault_ID`** | `0` | **`#Fault_ID`** | **`#Fault_ID`** | **`#Fault_ID`** | **`#Fault_ID`** |
| `Laddr` | `0` | **`#LADDR`** | **`#LADDR`** | **`#LADDR`** | `0` | `0` |
| `IoState` | `0` | **`#IO_state`** | `0` | `0` | `0` | `0` |
| `Channel` | `0` | **`#Channel`** | `0` | `0` | `0` | `0` |
| `CsgOB` | **`#Csg_OBnr`** | `0` | `0` | `0` | `0` | `0` |
| `CsgPrio` | **`#Csg_Prio`** | `0` | `0` | `0` | `0` | `0` |
| `BlockNr` | `0` | `0` | `0` | `0` | **`#BlockNr`** | **`#BlockNr`** |
| `BlockType` | `0` | `0` | `0` | `0` | **`#BlockType`** | **`#BlockType`** |
| `Area` | `0` | `0` | `0` | `0` | **`#Area`** | **`#Area`** |

`Laddr` is `HW_ANY`, so it accepts the `HW_IO`, `HW_ANY` and `HW_Device` the OBs hand over, and no conversion box is needed. If TIA names a start-information tag differently in your version, wire the tag of that meaning.

Classic start information, `FC_PerfFaultClassic`; the byte of the Temp section each input takes:

| Input | Type | Byte | OB80 | OB82 | OB83 | OB86 | OB121 | OB122 |
|---|---|---|---|---|---|---|---|---|
| `OB_Nr` | `Int` | – | `80` | `82` | `83` | `86` | `121` | `122` |
| `EvClass` | `Byte` | 0 | **`EV_CLASS`** | **`EV_CLASS`** | **`EV_CLASS`** | **`EV_CLASS`** | **`EV_CLASS`** | **`EV_CLASS`** |
| `FaultId` | `Byte` | 1 | **`FLT_ID`** | **`FLT_ID`** | **`FLT_ID`** | **`FLT_ID`** | **`SW_FLT`** | **`SW_FLT`** |
| `Byte4` | `Byte` | 4 | `16#0` | `16#0` | `16#0` | `16#0` | **`BLK_TYPE`** | **`BLK_TYPE`** |
| `Byte5` | `Byte` | 5 | `16#0` | **`IO_FLAG`** | **`MDL_TD`** | `16#0` | **`RESERVED_1`** | **`MEM_AREA`** |
| `ModAddr` | `Int` | 6 | `0` | **`MDL_ADDR`** | `0` | **`MDL_ADDR`** | `0` | `0` |
| `Word6` | `Word` | 6 | **`ERROR_INFO`** | `16#0` | **`MDL_ADDR`** | `16#0` | **`FLT_REG`** | **`MEM_ADDR`** |
| `Word8` | `Word` | 8 | `%LW8` | `%LW8` | **`RACK_NUM`** | `%LW8` | **`BLK_NUM`** | **`BLK_NUM`** |
| `Word10` | `Word` | 10 | `%LW10` | `%LW10` | **`MDL_TYPE`** | `%LW10` | `16#0` | `16#0` |

Each tag is the OB's own, `#OBxx_` followed by the name in the table. An `MDL_ADDR` the OB declares as a `Word` goes on `Word6`, with `0` on `ModAddr`.

### 7.6 An error OB your project does not have

The kit works without it, but that OB's events are then not counted. To count them, create the OB (*Add new block → Organization block*, SCL) with its call from 7.2, and **keep the reaction the CPU has without it**, because adding an OB changes that reaction:

| OB | Without the OB, the S7-1500… | So a new OB gets |
|---|---|---|
| OB80, time error | goes to **STOP when the cycle time is exceeded** (`Fault_ID` `16#01`); ignores the other time errors | after the call: `// Stop on cycle time exceeded, as with no OB80` and `IF #Fault_ID = 16#01 THEN STP(); END_IF;` |
| OB121, programming error | goes to **STOP** | after the call: `// Stop, as with no OB121` and `STP();` |
| OB82, OB83, OB86, OB122 | carries on (OB122: writes the buffer entry and stays in RUN) | nothing more |

A second cycle-time overrun in the same cycle stops the CPU whatever OB80 does. Agree any change of reaction with whoever owns the machine's safety concept.

## 8. Compile, compare, download

1. *Compile → Hardware and software (rebuild all).*
2. Open each DB and compare the *Offset* column. **A read addresses bytes, so these must match exactly:**

   | DB | Tag | Offset |
   |---|---|---|
   | `DB_PerfMon` | `WriteIdx` | 6.0 |
   | `DB_PerfMon` | `Seq` | 8.0 |
   | `DB_PerfMon` | `Edges_ms` | 16.0 |
   | `DB_PerfMon` | `OB80Total` | 52.0 |
   | `DB_PerfMon` | `BootDate` | 64.0 |
   | `DB_PerfMon` | `Ring` | 72.0 |
   | `DB_PerfMon` | `IsStarted` | 8232.0 |
   | `DB_PerfDiag` | `CpuFamily` | 4.0 |
   | `DB_PerfDiag` | `DiagSeq` | 8.0 |
   | `DB_PerfDiag` | `PrevBootDate` | 24.0 |
   | `DB_PerfDiag` | `Fault` | 60.0 |
   | `DB_PerfDiag` | `Led` | 180.0 |
   | `DB_PerfDiag` | `ImStatus` | 196.0 |
   | `DB_PerfDiag` | `CommLoad_pct` | 208.0 |
   | `DB_PerfDiag` | `IM0` | 260.0 |
   | `DB_PerfDiag` | `Step` | 324.0 |
   | `DB_PerfHealth` | `Reserve.Life` | 8.0 |
   | `DB_PerfHealth` | `PN.Life` | 26.0 |
   | `DB_PerfHealth` | `PN.Echo` | 27.0 |

3. *Download to device.* An S7-1500 loads new blocks and new OBs in RUN; the hardware changes of step 2 need a STOP. Read the list of actions before accepting it: look for blocks about to be deleted, and for *reinitialize*, which resets your DBs' actual values.
4. Start the CPU.

## 9. Confirm it runs

A watch table:

| Tag | Expect |
|---|---|
| `DB_PerfMon.Seq`, `WriteIdx` | `Seq` up by 1 each second, `WriteIdx` following, 0 to 119 |
| `DB_PerfMon.BootDate`, `BootTime`, `RestartCount` | today, UTC, and 1 or more after a STOP to RUN. **Still 0 means OB884 has no call:** step 6. **Back to 1 after every STOP to RUN means `DB_PerfMon` is not retained:** step 5 |
| `DB_PerfMon.Ring[0].CycMax_ms`, `Cycles`, `CommLoad_pct` | filled; `CommLoad_pct` -1 means `RT_INFO` refused it, see `DB_PerfDiag.RtRet` |
| `DB_PerfDiag.Step` | 1 within a second of a start |
| `DB_PerfDiag.Led[0..2]` | RUN/STOP, ERROR, MAINT: 1 off, 2 or 3 on, 4 or 5 flashing |
| `DB_PerfDiag.RtRet[0..3]` | 0 each. `16#8452` (shown as -31662) means `RT_INFO` wanted another INFO type: report it |
| `DB_PerfDiag.ImStatus` | `0` within seconds of a start: the identity is read. `16#FFFF` = not read yet since this start; any other value is the `STATUS` of a failed `Get_IM_Data` (look it up in the instruction's help, F1), retried every 2 seconds: check the CPU identifier in the OB880 line, step 6 |
| `DB_PerfDiag.IM0[0..1]` | `0` and `42` (`16#002A`, the PROFINET vendor id of Siemens); `IM0[2..21]` hold the order number as text |
| `DB_PerfDiag.Fault[i].Count` | rising for each error OB that is being called. A project with I/O not wired shows OB122 here |
| `DB_PerfDiag.Fault[i].EvClass` | `16#80` or more for an OB called through `FC_PerfFaultClassic`: the classic event class plus `16#80`, the mark of that form. Below `16#80` for `FC_PerfFault` |
| `DB_PerfHealth.PN.Life` | 1 and still, until a reader confirms it |

Compare the cycle times with the ones you noted in step 2. In STOP the kit's DBs keep their last values: the program does
not run.

Set the histogram once, before comparing anything: `DB_PerfMon.Edges_ms` holds the buckets' upper edges, by default
`2 | 5 | 10 | 20 | 40 | 60 | 100` ms.

## 10. The first read

```lot
DEFINE ROUTE S7ReadTest WITH TYPE SIEMENS_S7
    ADD S7_CONFIG
        WITH IP "192.168.1.20"
        WITH CPU_TYPE "S71500"
        WITH RACK 0
        WITH SLOT 1
        WITH PORT 102
        WITH CONNECTION_TYPE "OP"
        WITH READ_TIMEOUT 30000
        WITH WRITE_TIMEOUT 30000
    ADD EVENT ReadAll
        WITH SOURCE_TOPIC "s7test/cmd/read"
        WITH DESTINATION_TOPIC "s7test/res/read"
        WITH QUERY "{operation: READ, address: DB880.DBD0, data_type: DWORD, count: 2058}"
```

Publish anything to `s7test/cmd/read`. `s7test/res/read` answers with `{"success":true,…,"count":2058,"data":{"value_0":131140,…}}`: that first value is `16#00020044`, `LayoutVersion` 2 and `RecordSize` 68, and it proves the addressing. `DB881.DBD0` with `count: 81` reads `DB_PerfDiag`; its first value is `16#00020144`, layout 2 and 324 bytes. Remove the route afterwards.

**If something is wrong:**

| You see | It means |
|---|---|
| `Received error from PLC: Address out of range.` | wrong DB number, a DB shorter than the read, or optimized access still on |
| An error about access or protection | PUT/GET is off, or the access level does not allow it: step 2 |
| `Siemens S7 PLC is not connected` | the route has no connection: check the address, port 102, and `SLOT 1` |
| Route says added, but stays `Disconnected` | read the broker log; a tier limit is one cause, and each `ADD EVENT` counts as an action |
| `DB_PerfMon.RestartCount` still 0 | OB884 is missing or has no call: step 6 |
| `RestartCount` back to 1 after every STOP to RUN | `DB_PerfMon` is not retained: step 5 |
| `RestartCount` racing up, `Seq` not climbing | `OB_PerfBoot` was created as *Program cycle*: step 6 |
| Download to a simulator: "'FC_PerfStamp [FC883]' cannot be simulated" (or any block, OB1 too); the block's *Can be simulated with SIMATIC S7-PLCSIM* is greyed out | the project's *Support simulation during block compilation* is off: step 1 |
