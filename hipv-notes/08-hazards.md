# Pipeline hazards and the core top level

- Algorithm: one instruction **after** the other
- Pipeline: up to **five** instructions at once
- **Hazard**: overlapping would give a different result than the algorithm
  - **structural**: two instructions need the same hardware
  - **data**: an instruction needs a result that is not written yet
  - **control**: the next instruction is not known yet

## Structural hazards

- HIPV avoids them **by construction**:
  - two memory ports, instruction and data
  - register file with two read ports and one write port
  - separate adder for branch targets

## Data hazards

| Distance | Producer is in | Remedy | Where |
|---|---|---|---|
| 1 | Memory | forward `ForwardDataM` | Execute |
| 2 | Writeback | forward `ResultW` | Execute |
| 3 | writing this cycle | write-first read | register file |
| 4 or more | already written | none needed | |

![The hazard unit.](img/hazard.pdf){width=80%}

```systemverilog
  always_comb
    if      (RegWriteM & (Rs1E == RdM) & (Rs1E != 5'b0)) ForwardAE = FWD_MEM;
    else if (RegWriteW & (Rs1E == RdW) & (Rs1E != 5'b0)) ForwardAE = FWD_WB;
    else                                                 ForwardAE = FWD_RF;
  // ForwardBE: the same with Rs2E
```

- `Rs1E == RdM`: it writes **my** source register
- `RegWriteM`: it writes a register at all (stores and branches also have
  bits in the `rd` field)
- `Rs1E != 0`: `x0` is always zero
- Both M and W match: **M wins**, it holds the newer value

### Loads: no load-use stall unit

![A load followed by a dependent `add`. The `add` waits in Execute until the load data arrives.](img/hazard_loaduse.pdf)

- Classic pipeline: load data comes too late for forwarding, so a dedicated
  **load-use stall** is needed
- HIPV: the load **holds** the Memory stage until its data arrives
  - `ReadyM = 0`, the dependent instruction waits in Execute
  - `ForwardDataM` is the **load data**, `HoldE` refreshes the operand
- The hazard unit has **no stall outputs**. The handshake does the job.

## Control hazards

- Branches are resolved in **Execute**: by then Fetch and Decode hold
  instructions on the possibly wrong path
- HIPV fetches sequentially and **flushes** on a taken branch or jump:
  - Fetch loads `PCTargetE`, drops what it has, sets `DiscardF`
  - Decode clears `ValidD`
  - Execute and later stages are older than the branch, untouched

| Hazard | Remedy | Where |
|---|---|---|
| structural | separate ports and units | everywhere |
| RAW, distance 1 to 2 | forwarding | hazard unit, IEU |
| RAW, distance 3 | write-first read | register file |
| load-use, slow memory | back-pressure | `ReadyM` |
| forwarding during a stall | operand refresh | `HoldE` |
| taken branch, jump | flush | `PCSrcE` in IFU, IDU |

## The core top level

```systemverilog
module hipv_core (input  logic        clk, reset,
                  // OBI instruction port
                  output logic        ObiIReq,
                  input  logic        ObiIGnt,
                  output logic [31:0] ObiIAddr,
                  input  logic        ObiIRvalid,
                  input  logic [31:0] ObiIRdata,
                  // OBI data port
                  output logic        ObiDReq,
                  input  logic        ObiDGnt,
                  output logic [31:0] ObiDAddr,
                  output logic        ObiDWe,
                  output logic [3:0]  ObiDBe,
                  output logic [31:0] ObiDWdata,
                  input  logic        ObiDRvalid,
                  input  logic [31:0] ObiDRdata);
```

- Clock, reset and **two OBI master ports**: nothing else
- Purely structural: six instances `ifu`, `idu`, `ieu`, `lsu`, `wbu`,
  `hazard`
- Wires grouped by stage boundary F/D, D/E, E/M, M/W

## Performance and future work

- Correct first, fast later
- At most **one instruction every 3 cycles** (fetch), plus memory latency of
  loads and stores
- Each limitation is a self-contained improvement and a good student project:
  - overlapping fetches, prefetch buffer
  - branch prediction
  - store buffer
  - M extension as a multi-cycle unit in Execute
  - traps, interrupts and CSRs
  - trace port (RVFI) for formal verification
