# Integer execution unit (IEU)

## Introduction

Execute is the heart of the CPU, the stage in which the instruction does its work. Everything before it prepares the operands, and everything after it stores the results. In HIPV every operation in Execute finishes in one cycle. The stage executes arithmetic and logic instructions, such as `add`, `sub`, `and`, `or`, `xor`, shifts and comparisons, their immediate variants, including `lui` and `auipc`, the address computation `rs1 + imm` of loads and stores, the branches from `beq` to `bgeu`, and the jumps `jal` and `jalr`. The interface of the integer execution unit (IEU) is summarized in the table below.

| Group | Signals |
|---|---|
| Handshake with Decode | `ValidD` (in), `ReadyE` (out) |
| From Decode | operands, register numbers, controls |
| Forwarding | `ForwardAE`, `ForwardBE`, `ForwardDataM`, `ResultW` (in) |
| Redirect | `PCSrcE`, `PCTargetE` (out) |
| Handshake with Memory | `ValidE` (out), `ReadyM` (in) |
| To Memory | `ALUResultE`, `WriteDataE`, `PCPlus4E`, `RdE`, controls |

![The IEU: handshake and D/E registers, forwarding multiplexers, operand multiplexers, ALU and branch logic.](img/ieu.pdf)

## Handshake

The handshake of the IEU follows the same skeleton as Decode, and the D/E registers are loaded on `EnDE`. The only exception are the two operand registers, which are described below under refreshing the operands.

```systemverilog
  assign ReadyE = ~ValidEReg | ReadyM;
  assign EnDE   = ValidD & ReadyE;
  assign ValidE = ValidEReg;

  always_ff @(posedge clk)
    if (reset) ValidEReg <= 1'b0;
    else if (ReadyE) ValidEReg <= ValidD;
```

## Forwarding

An instruction in Execute may need a value that an earlier instruction has computed but not yet written into the register file. Instead of waiting, the IEU takes the value directly from a later stage. This is called forwarding. The hazard unit, described in a later chapter, drives the select signals `ForwardAE` and `ForwardBE`, and two multiplexers choose the value of each operand.

![Forwarding for operand A. The hazard unit drives `ForwardAE`, `fwdamux` selects the value.](img/forwarding.pdf){width=80%}

```systemverilog
  mux3 #(32) fwdamux(.D0(RD1E), .D1(ResultW), .D2(ForwardDataM), .S(ForwardAE), .Y(FwdAE));
  mux3 #(32) fwdbmux(.D0(RD2E), .D1(ResultW), .D2(ForwardDataM), .S(ForwardBE), .Y(WriteDataE));
```

| `ForwardAE` | Name | Value used |
|---|---|---|
| `00` | `FWD_RF` | `RD1E`, read in Decode |
| `01` | `FWD_WB` | `ResultW`, from Writeback |
| `10` | `FWD_MEM` | `ForwardDataM`, from Memory |

Two forwarding sources are needed because the producer of a value can be at two different distances from its consumer. When the consumer immediately follows the producer, the producer is in Memory while the consumer is in Execute, so the value is taken from Memory.

```
add  x1, x2, x3      # producer
sub  x4, x1, x3      # distance 1: add is in M when sub is in E -> FWD_MEM
```

When one instruction lies between them, the producer is already in Writeback, so the value is taken from Writeback.

```
add  x1, x2, x3      # producer
addi x5, x5, 1
sub  x4, x1, x3      # distance 2: add is in W when sub is in E -> FWD_WB
```

At a distance of three instructions, the producer writes the register file in the same cycle in which the consumer reads it in Decode, and the write-first register file is enough.

### Refreshing the operands

Forwarding alone is not quite enough in a pipeline with a handshake. An instruction can wait in Execute when Memory is not ready. Meanwhile its producer can leave Writeback, after which its value is no longer forwarded. The value `RD1E`, read in Decode before the producer wrote it, is then stale. To avoid this, the operand register is reloaded with the forwarded value in every cycle while the instruction waits.

```systemverilog
  assign HoldE = ValidEReg & ~ReadyM;
  mux2 #(32) rd1mux(.D0(FwdAE), .D1(RD1D), .S(EnDE), .Y(RD1NextE));
  flopenr #(32) rd1reg(.clk(clk), .reset(reset), .en(EnDE | HoldE),
                       .D(RD1NextE), .Q(RD1E));
```

| `EnDE` | `HoldE` | `rd1reg` loads |
|---|---|---|
| 1 | 0 | `RD1D`: new instruction from Decode |
| 0 | 1 | `FwdAE`: refresh while waiting |
| 0 | 0 | nothing |

![The refresh loop for operand A.](img/holde.pdf){width=75%}

In this way the last forwarded value before the producer leaves the pipeline is kept. As an example, consider the sequence `lw x5,0(x10)`, `addi x1,x0,77`, `sw x5,4(x10)`, `add x3,x1,x0`. The `add` waits behind the slow `sw` and sees `x1` in Writeback for one cycle only. Without the refresh it would use the stale value read in Decode.

## ALU

The first operand of the ALU is selected according to the table below. Besides the register `rs1`, it can be the PC or zero, which allows `lui` and `auipc` to reuse the adder of the ALU.

| `ALUSrcAE` | `SrcAE` | Example |
|---|---|---|
| `SRCA_RF` | `FwdAE` (`rs1`) | `add`, `lw` |
| `SRCA_PC` | `PCE` | `auipc x5, 0x12` gives `PC + 0x12000` |
| `SRCA_ZERO` | 0 | `lui x5, 0x12` gives `0x12000` |

The ALU itself is purely combinational and implements ten operations.

```systemverilog
  always_comb
    case (ALUControl)
      ALU_ADD:  Y = A + B;
      ALU_SUB:  Y = A - B;
      ALU_SLL:  Y = A << B[4:0];
      ALU_SLT:  Y = {31'b0, $signed(A) < $signed(B)};
      ALU_SLTU: Y = {31'b0, A < B};
      ALU_XOR:  Y = A ^ B;
      ALU_SRL:  Y = A >> B[4:0];
      ALU_SRA:  Y = $unsigned($signed(A) >>> B[4:0]);
      ALU_OR:   Y = A | B;
      ALU_AND:  Y = A & B;
      default:  Y = 32'b0;
    endcase
```

## Jump mechanism

Branches and jumps are resolved in Execute as well. The branch comparator `branchcmp` is separate from the ALU, so the ALU remains free, and the adder `targetadd` computes the target `PC + imm`. For `jalr` the target is `(rs1 + imm) & ~1`, computed by the ALU.

```systemverilog
  always_comb                                  // branchcmp
    case (Funct3E)
      3'b000:  TakenE = (A == B);                    // beq
      3'b001:  TakenE = (A != B);                    // bne
      3'b100:  TakenE = ($signed(A) < $signed(B));   // blt
      3'b101:  TakenE = ($signed(A) >= $signed(B));  // bge
      3'b110:  TakenE = (A < B);                     // bltu
      3'b111:  TakenE = (A >= B);                    // bgeu
      default: TakenE = 1'b0;
    endcase

  adder #(32) targetadd(.A(PCE), .B(ImmExtE), .Y(PCTargetBaseE));
  assign JalrTargetE = {ALUResultE[31:1], 1'b0};
  mux2 #(32) targetmux(.D0(PCTargetBaseE), .D1(JalrTargetE), .S(JalrE), .Y(PCTargetE));

  assign PCSrcE = ValidEReg & ReadyM & (JumpE | JalrE | (BranchE & TakenE));
```

The redirect signal `PCSrcE` fires exactly once, in the cycle in which a valid branch or jump leaves Execute, that is when `ReadyM` is asserted. A bubble never redirects the pipeline.
