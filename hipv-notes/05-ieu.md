# Integer execution unit (IEU)

## Introduction

- Execute is the **heart of the CPU**: here the instruction does its work
- Everything before it prepares operands, everything after it stores results
- Every operation finishes in **one cycle**
- Executed here:
  - arithmetic and logic: `add`, `sub`, `and`, `or`, `xor`, shifts, compares
  - immediates: `addi`, ..., `lui`, `auipc`
  - addresses of loads and stores: `rs1 + imm`
  - branches `beq` ... `bgeu`, jumps `jal`, `jalr`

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

```systemverilog
  assign ReadyE = ~ValidEReg | ReadyM;
  assign EnDE   = ValidD & ReadyE;
  assign ValidE = ValidEReg;

  always_ff @(posedge clk)
    if (reset) ValidEReg <= 1'b0;
    else if (ReadyE) ValidEReg <= ValidD;
```

- Same skeleton as Decode, the D/E registers are loaded on `EnDE`
- Exception: the two operand registers (see *refresh* below)

## Forwarding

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

**Why two sources?**

```
add  x1, x2, x3      # producer
sub  x4, x1, x3      # distance 1: add is in M when sub is in E -> FWD_MEM
```

```
add  x1, x2, x3      # producer
addi x5, x5, 1
sub  x4, x1, x3      # distance 2: add is in W when sub is in E -> FWD_WB
```

- Distance 3: the write-first register file is enough

### Refreshing the operands

- An instruction can **wait** in Execute when Memory is not ready
- Meanwhile its producer can **leave** Writeback and is no longer forwarded
- `RD1E` was read in Decode **before** the producer wrote it: stale
- So while the instruction waits, the operand register is **reloaded** with
  the forwarded value in every cycle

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

- The last forwarded value before the producer leaves is **kept**
- Example: `lw x5,0(x10)`, `addi x1,x0,77`, `sw x5,4(x10)`, `add x3,x1,x0`.
  The `add` waits behind the slow `sw` and sees `x1` in W for one cycle only.

## ALU

| `ALUSrcAE` | `SrcAE` | Example |
|---|---|---|
| `SRCA_RF` | `FwdAE` (`rs1`) | `add`, `lw` |
| `SRCA_PC` | `PCE` | `auipc x5, 0x12` gives `PC + 0x12000` |
| `SRCA_ZERO` | 0 | `lui x5, 0x12` gives `0x12000` |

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

- Ten operations, purely combinational
- `lui` and `auipc` reuse the adder by choosing operand A

## Jump mechanism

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

- `branchcmp` is separate from the ALU, `targetadd` computes `PC + imm`
- `jalr`: target `(rs1 + imm) & ~1` from the ALU
- `PCSrcE` fires **once**, in the cycle a valid branch or jump **leaves**
  Execute (`ReadyM`). A bubble never redirects.
