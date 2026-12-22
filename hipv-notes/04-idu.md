# Instruction decode unit (IDU)

## Introduction

The second stage of the pipeline is where hardware meets software. The instruction set shows up most directly in this stage: every new instruction starts here, with a new opcode and new control signals. The instruction decode unit (IDU) has three tasks. It decodes the instruction into control signals for the later stages, it extends the immediate to 32 bits, and it reads the register file, while the write into the register file comes from Writeback. The interface of the IDU is summarized in the table below.

| Group | Signals |
|---|---|
| Handshake with Fetch | `ValidF` (in), `ReadyD` (out) |
| From Fetch | `InstrF`, `PCF`, `PCPlus4F` |
| Jump from Execute | `PCSrcE` |
| Handshake with Execute | `ValidD` (out), `ReadyE` (in) |
| Write port, from Writeback | `RegWriteW`, `RdW`, `ResultW` |
| Stage outputs | operands, register numbers, `Funct3D`, control signals |

The structure of the unit is shown in the figure below.

![The IDU: handshake logic and F/D pipeline registers, control decoder `idudec`, immediate extension `extend` and register file `regfile`.](img/idu.pdf)

## Handshake and pipeline registers

The IDU is the first stage that uses the common skeleton introduced in the chapter on the pipeline. Its handshake logic is shown in the figure and code below.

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

When `EnFD` is 1, the F/D pipeline registers update, and when it is 0 they hold their values. The register `ValidDReg` is a delayed copy of `ValidF`. The label must move together with the instruction it labels, because after the clock edge `ValidF` already describes the next instruction. When `PCSrcE` is asserted, the instruction in Decode lies behind a taken branch, so it is flushed by clearing `ValidD`.

## Instruction fields

The register numbers and the `funct3` field are taken directly from fixed positions of the instruction.

```systemverilog
  assign Rs1D    = InstrD[19:15];
  assign Rs2D    = InstrD[24:20];
  assign RdD     = InstrD[11:7];
  assign Funct3D = InstrD[14:12];
```

| Bits | 31:25 | 24:20 | 19:15 | 14:12 | 11:7 | 6:0 |
|---|---|---|---|---|---|---|
| R-type | `funct7` | `rs2` | `rs1` | `funct3` | `rd` | `opcode` |

RISC-V keeps the fields `rs1`, `rs2` and `rd` in the same place in every instruction format. Thanks to this, the register file can be read before the instruction is fully decoded.

## Control decoder

The control decoder takes three inputs. The `opcode` gives the kind of instruction, `funct3` selects the operation, the branch condition or the access size, and `funct7[5]` distinguishes `add` from `sub` and `srl` from `sra`. From them it produces the control signals for the ALU (`ALUControlD`, `ALUSrcAD`, `ALUSrcBD`), for branches and jumps (`BranchD`, `JumpD`, `JalrD`), for memory (`MemWriteD`), for writeback (`RegWriteD`, `ResultSrcD`) and for the extension unit (`ImmSrcD`). All encodings are defined in the package `hipv_pkg`, which is shared by Decode and Execute.

### Main decoder

The main decoder produces all control signals except the exact ALU operation.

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

Each line of the `case` statement sets all control signals of one opcode at once, so the table in the code is in fact the truth table of the decoder. Unknown opcodes, including `ecall`, `ebreak` and `fence`, which HIPV does not implement, decode as a nop.

### ALU decoder

The ALU decoder determines the exact ALU operation from `ALUOpD`, `funct3` and `funct7[5]`.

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

The instruction `sub` exists only in the R-type format. An `addi` whose bit 30 happens to be set is still an `addi`, which is why `RtypeSubD` also checks `OpD[5]`, the bit that distinguishes R-type from I-type instructions.

## Immediate extension

The extension unit collects the immediate bits, which are scattered across the instruction in different ways in each format, and sign-extends them to 32 bits.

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

The sign bit is always `InstrD[31]`, regardless of the format, so the sign extension can start before the format is known. The offsets of B-type and J-type instructions are expressed in units of two bytes, so their bit 0 is always 0.

## Worked examples

The table below shows the outputs of the decoder for three instructions.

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

The instructions `sub` and `addi` share the same `ALUOpD`, and it is `RtypeSubD` that tells them apart. For `jal` the ALU is not needed at all. The target adder in Execute computes `PC + imm`, and the destination register receives `PC + 4`.

## Register file

The register file holds the 32 general-purpose registers of RV32I.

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

The declaration `logic [31:0] RF[31:0]` describes 32 entries of 32 bits each, 1024 flip-flops in total. The width is given before the name and the number of entries after it. Reading `RF[A1]` selects an entry with a signal, which synthesizes into a 32-to-1 multiplexer. Writes are synchronous and never go to `x0`. Reads are asynchronous, and `x0` always reads as 0.

The read ports implement a write-first behavior: a read of the register that is being written in the same cycle returns the new value `WD3`. This removes one data hazard without any extra logic in the pipeline, as we will see in the chapter on hazards.
