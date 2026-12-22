# Pipeline hazards and the core top level

The algorithm executes one instruction after the other, while the pipeline works on up to five instructions at once. A hazard is a situation in which this overlapping would give a different result than the algorithm. There are three kinds of hazards. A structural hazard occurs when two instructions need the same hardware. A data hazard occurs when an instruction needs a result that has not been written yet. A control hazard occurs when the next instruction is not known yet. In this chapter we see how HIPV deals with each of them and then assemble the core.

## Structural hazards

HIPV avoids structural hazards by construction. It has two memory ports, one for instructions and one for data. Its register file has two read ports and one write port, so Decode and Writeback never compete for it. Branch targets are computed by a separate adder, so they never compete with the ALU.

## Data hazards

How a data hazard is resolved depends on the distance between the producer of a value and its consumer, as summarized in the table below.

| Distance | Producer is in | Remedy | Where |
|---|---|---|---|
| 1 | Memory | forward `ForwardDataM` | Execute |
| 2 | Writeback | forward `ResultW` | Execute |
| 3 | writing this cycle | write-first read | register file |
| 4 or more | already written | none needed | |

The forwarding decisions are made by the hazard unit, shown in the figure below.

![The hazard unit.](img/hazard.pdf){width=80%}

```systemverilog
  always_comb
    if      (RegWriteM & (Rs1E == RdM) & (Rs1E != 5'b0)) ForwardAE = FWD_MEM;
    else if (RegWriteW & (Rs1E == RdW) & (Rs1E != 5'b0)) ForwardAE = FWD_WB;
    else                                                 ForwardAE = FWD_RF;
  // ForwardBE: the same with Rs2E
```

Each condition in the code has a clear meaning. The comparison `Rs1E == RdM` checks whether the later instruction writes my source register. The term `RegWriteM` checks whether it writes a register at all, which is necessary because stores and branches also have bits in the position of the `rd` field. The term `Rs1E != 0` excludes `x0`, which is always zero. When both Memory and Writeback match, Memory wins, because it holds the newer value.

### Loads: no load-use stall unit

In a classic pipeline, the data of a load arrive too late to be forwarded to an instruction that uses them immediately, so a dedicated load-use stall unit is needed. HIPV does not need one. The load holds the Memory stage until its data arrive, so `ReadyM` is 0 and the dependent instruction waits in Execute. When the data arrive, `ForwardDataM` carries the loaded value, and the operand refresh controlled by `HoldE` picks it up. The hazard unit therefore has no stall outputs at all, because the handshake does the job.

![A load followed by a dependent `add`. The `add` waits in Execute until the load data arrives.](img/hazard_loaduse.pdf)

## Control hazards

Branches are resolved in Execute. By the time a branch is resolved, Fetch and Decode already hold instructions that may lie on the wrong path. HIPV fetches sequentially and flushes these instructions when a branch is taken or a jump is executed. Fetch loads `PCTargetE`, drops what it has and sets `DiscardF`, and Decode clears `ValidD`. Execute and the later stages hold instructions that are older than the branch, so they are left untouched.

The table below summarizes all hazards and their remedies.

| Hazard | Remedy | Where |
|---|---|---|
| structural | separate ports and units | everywhere |
| RAW, distance 1 to 2 | forwarding | hazard unit, IEU |
| RAW, distance 3 | write-first read | register file |
| load-use, slow memory | back-pressure | `ReadyM` |
| forwarding during a stall | operand refresh | `HoldE` |
| taken branch, jump | flush | `PCSrcE` in IFU, IDU |

## The core top level

The top level of the core, `hipv_core`, has only a clock, a reset and two OBI master ports.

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

The module is purely structural. It contains six instances, `ifu`, `idu`, `ieu`, `lsu`, `wbu` and `hazard`, and the wires between them are grouped by the stage boundaries F/D, D/E, E/M and M/W.

## Performance and future work

The design of HIPV follows the principle of correct first, fast later. The core executes at most one instruction every three cycles, a limit set by the fetch unit, and loads and stores add the latency of the memory. Each of these limitations can be removed by a self-contained improvement. Fetches can be overlapped with a prefetch buffer, branches can be predicted, and stores can be buffered. The M extension can be added as a multi-cycle unit in Execute, traps, interrupts and control and status registers can be implemented, and a trace port (RVFI) can be added for formal verification.
