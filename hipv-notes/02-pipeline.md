# The five-stage pipeline and the valid/ready handshake

## The HIPV SoC on the levels of abstraction

![The HIPV SoC at six levels of abstraction. We design at the register-transfer level, the tools, the FPGA vendor and the foundry take care of the levels below.](img/abstraction-levels.pdf){width=85%}

- **System level**: blocks and connections, no internal detail
  - `hipv_core`, OBI crossbar, 64 KiB RAM, UART, timer, GPIO
- **Algorithmic level**: what the core computes, no clock, no registers
- **Register-transfer level (RTL)**: registers and the logic between them,
  per clock edge. **This is where we design.**
- **Gate level**: netlist of FPGA primitives (`LUT6`, `FDRE`, `CARRY4`,
  `RAMB36E1`), produced by synthesis
- **Transistor and material level**: CMOS cells in a 28 nm process, done by
  the FPGA vendor and the foundry
- Design goes top-down, synthesis goes further down automatically,
  verification compares levels

## The core as an algorithm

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

- **HIPV** implements **RV32I** only: no multiply/divide, no floating point,
  no CSRs, no interrupts
- The pipeline must give **exactly the same result** as this algorithm,
  only faster

## The five stages

![The HIPV core at RTL: five pipeline stages with their handshakes, the redirect and write-back feedback, the two OBI ports and the hazard unit.](img/hipv-pipeline.pdf)

| Stage | Unit | Job |
|---|---|---|
| F | IFU | fetch the instruction at `PC`, compute `PC + 4` |
| D | IDU | decode, extend the immediate, read the register file |
| E | IEU | ALU operation, branch decision, jump target |
| M | LSU | load and store over OBI |
| W | WBU | write the result into the register file |

- Each stage is **its own module**, with pipeline registers at its input
- The top level `hipv_core` only wires the stages together
- Two **OBI master ports**: instruction (IFU) and data (LSU)

## Why a handshake between stages

- Textbook pipeline: every stage passes its data on **every** cycle
- HIPV is not that simple:
  - memory takes **several cycles**, so a later stage may be **busy**
    (a **stall**)
  - Fetch waits for memory, so an earlier stage may have **nothing to send**
    (a **bubble**)
- Instead of one central controller that knows everything, each pair of
  neighbouring stages agrees locally: **valid/ready handshake**
- Why: the same mechanism works for any latency of memory, and each stage
  can be designed and tested alone

| Signal | Driven by | Meaning |
|---|---|---|
| `valid` | sender | my data output carries a real item |
| `ready` | receiver | I can accept an item at this edge |
| `data` | sender | the item, meaningful only while `valid = 1` |

![The four combinations of `valid` and `ready`. An item is transferred in every cycle where both are high.](img/handshake_cases.pdf)

| `valid` | `ready` | What happens |
|---|---|---|
| 0 | 0 | idle |
| 0 | 1 | **bubble**: room, nothing to send |
| 1 | 0 | **stall**: sender holds its item |
| 1 | 1 | **transfer** at the clock edge |

**Rules of the handshake**

1. Once `valid` is 1, it **stays** 1 with stable data until the transfer
2. `valid` must **not depend** on `ready` (otherwise a combinational loop)
3. `data` is meaningful **only** while `valid` is 1
4. A transfer moves **one** item at **one** clock edge

## The common skeleton of a stage

Every stage from Decode onward has the same three lines:

```systemverilog
assign ReadyX = ~ValidXReg | <my output leaves this cycle>;
assign EnYX   = ValidY & ReadyX;          // transfer from the previous stage
always_ff @(posedge clk)
  if (reset) ValidXReg <= 1'b0;
  else if (ReadyX) ValidXReg <= ValidY;   // valid bit travels with the data
```

- `ReadyX`: the stage is **empty**, or its instruction is **drained** this cycle
- `EnYX`: loads the pipeline registers of the stage
- `ValidXReg`: the **valid bit**, a register because it must move through
  the pipeline at the same pace as the instruction it labels

![Valid travels forward and ready travels backward between neighbouring stages. The redirect `PCSrcE` clears valid in Fetch and Decode.](img/valid-ready-chain.pdf)

- `valid` goes **forward**, registered in every stage
- `ready` goes **backward**, a combinational chain from Writeback to Fetch
- A stall propagates back only until the first **bubble**
