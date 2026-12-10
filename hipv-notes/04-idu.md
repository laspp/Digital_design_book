# Instruction decode unit (IDU)

## Introduction

- Second stage: here **hardware meets software**
- The instruction set shows up most directly in this stage: a new
  instruction starts here, with a new opcode and new control signals
- Tasks:
  - **decode** the instruction into control signals for later stages
  - **extend** the immediate to 32 bits
  - **read** the register file (the write comes from Writeback)

| Group | Signals |
|---|---|
| Handshake with Fetch | `ValidF` (in), `ReadyD` (out) |
| From Fetch | `InstrF`, `PCF`, `PCPlus4F` |
| Jump from Execute | `PCSrcE` |
| Handshake with Execute | `ValidD` (out), `ReadyE` (in) |
| Write port, from Writeback | `RegWriteW`, `RdW`, `ResultW` |
| Stage outputs | operands, register numbers, `Funct3D`, control signals |

![The IDU: handshake logic and F/D pipeline registers, control decoder `idudec`, immediate extension `extend` and register file `regfile`.](img/idu.pdf)

## Handshake and pipeline registers

![The handshake logic of the IDU.](img/idu-handshake.pdf){width=75%}

```systemverilog
  assign ReadyD = ~ValidDReg | ReadyE;   // empty, or drained this cycle
  assign EnFD   = ValidF & ReadyD;       // transfer from Fetch
  assign ValidD = ValidDReg & ~PCSrcE;   // hide the wrong path

  always_ff @(posedge clk)
    if (reset) ValidDReg <= 1'b0;
    else if (ReadyD) ValidDReg <= ValidF;

  flopenr #(32) instrreg  (.clk(clk), .reset(reset), .en(EnFD), .D(InstrF),   .Q(InstrD));
  flopenr #(32) pcreg     (.clk(clk), .reset(reset), .en(EnFD), .D(PCF),      .Q(PCD));
  flopenr #(32) pcplus4reg(.clk(clk), .reset(reset), .en(EnFD), .D(PCPlus4F), .Q(PCPlus4D));
```

- `EnFD = 1`: **update** the F/D registers, `EnFD = 0`: **hold**
- `ValidDReg`: delayed copy of `ValidF`. The label must move with the
  instruction it labels: after the edge, `ValidF` already describes the next
  instruction.
- `PCSrcE`: the instruction in Decode is behind a taken branch, so it is
  **flushed** by clearing `ValidD`

## Instruction fields

```systemverilog
  assign Rs1D    = InstrD[19:15];
  assign Rs2D    = InstrD[24:20];
  assign RdD     = InstrD[11:7];
  assign Funct3D = InstrD[14:12];
```

| Bits | 31:25 | 24:20 | 19:15 | 14:12 | 11:7 | 6:0 |
|---|---|---|---|---|---|---|
| R-type | `funct7` | `rs2` | `rs1` | `funct3` | `rd` | `opcode` |

- RISC-V keeps `rs1`, `rs2` and `rd` in the **same place** in every format:
  the register file can be read before the instruction is fully decoded

## Control decoder

- Inputs: `opcode` (kind of instruction), `funct3` (which operation, branch
  or size), `funct7[5]` (`add`/`sub`, `srl`/`sra`)
- Outputs: control signals for
  - the ALU: `ALUControlD`, `ALUSrcAD`, `ALUSrcBD`
  - branches and jumps: `BranchD`, `JumpD`, `JalrD`
  - memory: `MemWriteD`
  - writeback: `RegWriteD`, `ResultSrcD`
  - the extension unit: `ImmSrcD`
- All encodings live in the package `hipv_pkg`, shared by Decode and Execute

### Main decoder

```systemverilog
  assign {RegWriteD, ImmSrcD, ALUSrcAD, ALUSrcBD, MemWriteD, ResultSrcD,
          BranchD, JumpD, JalrD, ALUOpD} = ControlsD;

  //                        RegWr ImmSrc SrcA       SrcB  MemWr ResultSrc   Br    Jump  Jalr  ALUOp
  always_comb
    case (OpD)
      OP_RTYPE:  ControlsD = {1'b1, IMM_I, SRCA_RF,   1'b0, 1'b0, RESULT_ALU, 1'b0, 1'b0, 1'b0, 2'b10};
      OP_IALU:   ControlsD = {1'b1, IMM_I, SRCA_RF,   1'b1, 1'b0, RESULT_ALU, 1'b0, 1'b0, 1'b0, 2'b10};
      OP_LOAD:   ControlsD = {1'b1, IMM_I, SRCA_RF,   1'b1, 1'b0, RESULT_MEM, 1'b0, 1'b0, 1'b0, 2'b00};
      OP_STORE:  ControlsD = {1'b0, IMM_S, SRCA_RF,   1'b1, 1'b1, RESULT_ALU, 1'b0, 1'b0, 1'b0, 2'b00};
      OP_BRANCH: ControlsD = {1'b0, IMM_B, SRCA_RF,   1'b0, 1'b0, RESULT_ALU, 1'b1, 1'b0, 1'b0, 2'b01};
      OP_JAL:    ControlsD = {1'b1, IMM_J, SRCA_RF,   1'b0, 1'b0, RESULT_PC4, 1'b0, 1'b1, 1'b0, 2'b00};
      OP_JALR:   ControlsD = {1'b1, IMM_I, SRCA_RF,   1'b1, 1'b0, RESULT_PC4, 1'b0, 1'b0, 1'b1, 2'b00};
      OP_LUI:    ControlsD = {1'b1, IMM_U, SRCA_ZERO, 1'b1, 1'b0, RESULT_ALU, 1'b0, 1'b0, 1'b0, 2'b00};
      OP_AUIPC:  ControlsD = {1'b1, IMM_U, SRCA_PC,   1'b1, 1'b0, RESULT_ALU, 1'b0, 1'b0, 1'b0, 2'b00};
      default:   ControlsD = 15'b0;  // unimplemented opcode: nop
    endcase
```

- One line per opcode sets **all** control signals at once: the table in
  the code is the truth table of the decoder
- Unknown opcodes (also `ecall`, `ebreak`, `fence`) decode as **nop**

### ALU decoder

```systemverilog
  assign RtypeSubD = Funct7b5D & OpD[5];

  always_comb
    if (ALUOpD == 2'b10)
      case (Funct3D)
        3'b000:  ALUControlD = RtypeSubD ? ALU_SUB : ALU_ADD;
        3'b001:  ALUControlD = ALU_SLL;
        3'b010:  ALUControlD = ALU_SLT;
        3'b011:  ALUControlD = ALU_SLTU;
        3'b100:  ALUControlD = ALU_XOR;
        3'b101:  ALUControlD = Funct7b5D ? ALU_SRA : ALU_SRL;
        3'b110:  ALUControlD = ALU_OR;
        default: ALUControlD = ALU_AND;
      endcase
    else ALUControlD = ALU_ADD;  // address and target computation
```

- `sub` exists only as R-type: `addi` with bit 30 set is still `addi`,
  hence `OpD[5]` in `RtypeSubD`

## Immediate extension

```systemverilog
  always_comb
    case (ImmSrcD)
      IMM_I:   ImmExtD = {{20{InstrD[31]}}, InstrD[31:20]};
      IMM_S:   ImmExtD = {{20{InstrD[31]}}, InstrD[31:25], InstrD[11:7]};
      IMM_B:   ImmExtD = {{20{InstrD[31]}}, InstrD[7], InstrD[30:25], InstrD[11:8], 1'b0};
      IMM_J:   ImmExtD = {{12{InstrD[31]}}, InstrD[19:12], InstrD[20], InstrD[30:21], 1'b0};
      IMM_U:   ImmExtD = {InstrD[31:12], 12'b0};
      default: ImmExtD = 32'b0;
    endcase
```

- Collect the scattered immediate bits, sign-extend to 32 bits
- The sign bit is **always** `InstrD[31]`: sign extension can start early
- B and J offsets are in units of 2 bytes, bit 0 is 0

## Worked examples

| Signal | `sub x3, x1, x2` | `addi x5, x5, 1` | `jal x1, 16` |
|---|---|---|---|
| `InstrD` | `0x402081B3` | `0x00128293` | `0x010000EF` |
| `OpD` | `0110011` | `0010011` | `1101111` |
| `RegWriteD` | 1 | 1 | 1 |
| `ImmSrcD` | `IMM_I` (unused) | `IMM_I` | `IMM_J` |
| `ALUSrcBD` | 0 | 1 | 0 |
| `ResultSrcD` | `RESULT_ALU` | `RESULT_ALU` | `RESULT_PC4` |
| `Branch/Jump/Jalr` | 0/0/0 | 0/0/0 | 0/1/0 |
| `ALUOpD` | `10` | `10` | `00` |
| `ALUControlD` | `ALU_SUB` | `ALU_ADD` | `ALU_ADD` (unused) |
| `ImmExtD` | unused | `0x00000001` | `0x00000010` |

- `sub` and `addi` share `ALUOpD`, `RtypeSubD` tells them apart
- `jal`: the ALU is not needed, the **target adder** in Execute computes
  `PC + imm`, the register gets `PC + 4`

## Register file

```systemverilog
module regfile (input  logic        clk, WE3,
                input  logic [4:0]  A1, A2, A3,
                input  logic [31:0] WD3,
                output logic [31:0] RD1, RD2);

  logic [31:0] RF[31:0];

  always_ff @(posedge clk)                    // synchronous write
    if (WE3 & (A3 != 5'b0)) RF[A3] <= WD3;

  // combinational read with write-first bypass
  assign RD1 = (A1 == 5'b0) ? 32'b0 : (WE3 & (A1 == A3)) ? WD3 : RF[A1];
  assign RD2 = (A2 == 5'b0) ? 32'b0 : (WE3 & (A2 == A3)) ? WD3 : RF[A2];
endmodule
```

- `logic [31:0] RF[31:0]`: 32 entries of 32 bits, 1024 flip-flops
  - width before the name, number of entries after it
- `RF[A1]`: entry selected by a signal, a **32:1 multiplexer**
- **Write**: synchronous, never to `x0`
- **Read**: asynchronous, `x0` always reads 0
- **Write-first**: a read of the register being written returns `WD3`.
  This removes one data hazard without any extra logic in the pipeline.
