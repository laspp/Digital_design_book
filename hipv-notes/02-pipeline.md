# The five-stage pipeline and the valid/ready handshake

In this part of the notes we build the HIPV core, a pipelined processor that implements the RV32I instruction set. Before we design the individual stages, we place the core among the levels of abstraction, describe what it must compute and introduce the mechanism that connects its stages, the valid/ready handshake.

## The HIPV SoC on the levels of abstraction

The figure below shows the HIPV SoC at six levels of abstraction. At the system level we see only blocks and their connections, without internal detail: the core `hipv_core`, the OBI crossbar, 64 KiB of RAM, the UART, the timer and the GPIO. At the algorithmic level we describe what the core computes, without a clock and without registers. At the register transfer level (RTL) we describe the registers and the logic between them, clock edge by clock edge. This is the level at which we design.

Below RTL, synthesis produces the gate level, a netlist of FPGA primitives such as `LUT6`, `FDRE`, `CARRY4` and `RAMB36E1`. The lowest level, transistors and materials, consists of CMOS cells in a 28 nm process and is the work of the FPGA vendor and the foundry. Design proceeds top-down, synthesis carries the design further down automatically, and verification compares the levels with each other.

![The HIPV SoC at six levels of abstraction. We design at the register-transfer level, the tools, the FPGA vendor and the foundry take care of the levels below.](img/abstraction-levels.pdf){width=85%}

## The core as an algorithm

At the algorithmic level, the core repeats the same loop forever. It fetches the instruction at the address given by the program counter, decodes it, reads the source registers and then, depending on the operation, computes a result, accesses memory or changes the program counter.

```text
PC = 0
forever:
  instr = mem[PC]                               # fetch
  op, rd, rs1, rs2, imm = decode(instr)         # decode
  a = x[rs1];  b = x[rs2]
  case op:                                      # execute, memory, write back
    ALU:    x[rd] = alu(op, a, b or imm);  PC = PC + 4
    LOAD:   x[rd] = mem[a + imm];          PC = PC + 4
    STORE:  mem[a + imm] = b;              PC = PC + 4
    BRANCH: PC = taken(op, a, b) ? PC + imm : PC + 4
    JAL:    x[rd] = PC + 4;                PC = PC + imm
    JALR:   x[rd] = PC + 4;                PC = (a + imm) & ~1
```

HIPV implements only RV32I. It has no multiply and divide instructions, no floating point, no control and status registers and no interrupts. The pipelined implementation must give exactly the same result as this algorithm, only faster.

## The five stages

The core is divided into five pipeline stages, shown in the figure and summarized in the table below.

![The HIPV core at RTL: five pipeline stages with their handshakes, the redirect and write-back feedback, the two OBI ports and the hazard unit.](img/hipv-pipeline.pdf)

| Stage | Unit | Job |
|---|---|---|
| F | IFU | fetch the instruction at `PC`, compute `PC + 4` |
| D | IDU | decode, extend the immediate, read the register file |
| E | IEU | ALU operation, branch decision, jump target |
| M | LSU | load and store over OBI |
| W | WBU | write the result into the register file |

Each stage is its own module, with pipeline registers at its input, and the top level `hipv_core` only wires the stages together. The core has two OBI master ports, one for instructions, used by the IFU, and one for data, used by the LSU.

## Why a handshake between stages

In the textbook pipeline every stage passes its data on to the next one in every cycle. HIPV is not that simple. A memory access takes several cycles, so a later stage may be busy and unable to accept a new instruction, which is called a stall. Fetch waits for memory as well, so an earlier stage may have nothing to send, which is called a bubble.

Instead of one central controller that knows the state of the whole pipeline, each pair of neighboring stages agrees locally, using a valid/ready handshake. The reason for this choice is twofold. The same mechanism works for any memory latency, and each stage can be designed and tested on its own. The handshake uses three signals, listed in the table below.

| Signal | Driven by | Meaning |
|---|---|---|
| `valid` | sender | my data output carries a real item |
| `ready` | receiver | I can accept an item at this edge |
| `data` | sender | the item, meaningful only while `valid = 1` |

The two control signals give four combinations, shown in the figure and table below. An item is transferred in every cycle in which both signals are high.

![The four combinations of `valid` and `ready`. An item is transferred in every cycle where both are high.](img/handshake_cases.pdf)

| `valid` | `ready` | What happens |
|---|---|---|
| 0 | 0 | idle |
| 0 | 1 | **bubble**: room, nothing to send |
| 1 | 0 | **stall**: sender holds its item |
| 1 | 1 | **transfer** at the clock edge |

The handshake obeys four rules. Once `valid` is 1, it stays 1, with stable data, until the transfer takes place. The signal `valid` must not depend on `ready`, because that would create a combinational loop between the two stages. The data are meaningful only while `valid` is 1. Finally, a transfer moves exactly one item at one clock edge.

## The common skeleton of a stage

Every stage from Decode onward contains the same three lines.

```systemverilog
assign ReadyX = ~ValidXReg | <my output leaves this cycle>;
assign EnYX   = ValidY & ReadyX;          // transfer from the previous stage
always_ff @(posedge clk)
  if (reset) ValidXReg <= 1'b0;
  else if (ReadyX) ValidXReg <= ValidY;   // valid bit travels with the data
```

The signal `ReadyX` says that the stage can accept a new instruction, because it is either empty or its current instruction leaves this cycle. The signal `EnYX` marks a transfer from the previous stage and loads the pipeline registers of the stage. The register `ValidXReg` holds the valid bit. It must be a register, because it has to move through the pipeline at the same pace as the instruction it labels.

![Valid travels forward and ready travels backward between neighbouring stages. The redirect `PCSrcE` clears valid in Fetch and Decode.](img/valid-ready-chain.pdf)

As the figure shows, valid travels forward and is registered in every stage, while ready travels backward as a combinational chain from Writeback to Fetch. A stall therefore propagates back through the pipeline only until it reaches the first bubble, where there is room to absorb it.
