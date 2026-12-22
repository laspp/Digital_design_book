# Load/store unit (LSU)

## Introduction

The fourth stage of the pipeline is the Memory stage, implemented by the load/store unit (LSU). It uses the same building blocks as the stages before it: a handshake, pipeline registers and an FSM. Its job is to access memory over OBI for loads and stores. Unlike the IFU, it also writes to memory. Every other instruction passes through the stage in one cycle. The LSU also forwards its result back to Execute. Its interface is summarized in the table below.

| Group | Signals |
|---|---|
| Handshake with Execute | `ValidE` (in), `ReadyM` (out) |
| Handshake with Writeback | `ValidM` (out), `ReadyW` (in) |
| To Writeback | `ALUResultM`, `ReadDataM`, `PCPlus4M`, `RdM`, `RegWriteM`, `ResultSrcM` |
| Forwarding | `ForwardDataM` |
| Data memory (OBI) | `ObiReqM`, `ObiAddrM`, `ObiWeM`, `ObiBeM`, `ObiWdataM` (out), `ObiGntM`, `ObiRvalidM`, `ObiRdataM` (in) |

![The LSU: handshake and valid bit, E/M registers, controller `lsuctrl`, OBI signals, read path and forwarding multiplexer.](img/lsu.pdf)

## Handshake: hold the stage until memory is done

The handshake of the LSU differs from that of the earlier stages in one respect: a load or store may not leave the stage before its memory transaction is complete.

```systemverilog
  assign MemOpM = MemWriteM | (ResultSrcM == RESULT_MEM);   // store or load
  assign ValidM = ValidMReg & (~MemOpM | DoneM);
  assign ReadyM = ~ValidMReg | (ValidM & ReadyW);
  assign EnEM   = ValidE & ReadyM;
```

An instruction that does not access memory is valid at once, while a load or store becomes valid only when its transaction is done. While a load waits for its data, `ReadyM` is 0, so Execute, Decode and Fetch stall behind it through back-pressure. No central stall logic is needed.

## Controller `lsuctrl`

A memory transaction lasts several cycles, so the LSU must remember where it is, which is the task of the controller `lsuctrl`. It is simpler than `ifuctrl`, because an instruction that has reached Memory always completes and never needs to be discarded. The controller has three states, shown in the figure below. In `IDLE` it moves to `WAIT_RESP` when the request is granted (`MemReqM & ObiGntM`). In `WAIT_RESP` it moves to `DONE` when the response arrives (`ObiRvalidM`). In `DONE` it returns to `IDLE` when Writeback accepts the instruction (`ReadyW`).

![The LSU controller.](img/lsuctrl-fsm.pdf){width=60%}

The outputs of the controller are the OBI request, the signal that captures the read data, and the signal that marks the end of the transaction.

```systemverilog
  assign ObiReqM  = (State == IDLE) & MemReqM;        // Mealy
  assign CaptureM = (State == WAIT_RESP) & ObiRvalidM; // Mealy
  assign DoneM    = (State == DONE);                  // Moore
```

The figure below shows a load, an instruction that does not access memory and a store passing through the Memory stage. A load or store takes at least three cycles in this stage.

![A load, a non-memory instruction and a store in the Memory stage.](img/lsu_access.pdf)

## Address, byte enables, write data

Memory is accessed in whole words. The byte enables tell the memory which of the four bytes of the word are meant, and a shift moves the write data into the correct byte lane.

```systemverilog
  assign AddrLsbM  = ALUResultM[1:0];
  assign ObiAddrM  = {ALUResultM[31:2], 2'b00};        // word aligned
  assign ObiWeM    = MemWriteM;
  assign ObiWdataM = WriteDataM << {AddrLsbM, 3'b000}; // into its byte lane

  always_comb
    case (Funct3M[1:0])
      2'b00:   ObiBeM = 4'b0001 << AddrLsbM;              // sb/lb
      2'b01:   ObiBeM = AddrLsbM[1] ? 4'b1100 : 4'b0011;  // sh/lh
      default: ObiBeM = 4'b1111;                          // sw/lw
    endcase
```

Misaligned accesses, for example a word access at an address that is not a multiple of four, are not supported.

## Load data

On the read side, the word returned by memory is captured in a register, shifted so that the addressed byte or halfword is at the bottom, and then sign-extended or zero-extended according to the type of the load.

```systemverilog
  flopenr #(32) rawreg(.clk(clk), .reset(reset), .en(CaptureM), .D(ObiRdataM), .Q(ReadRawM));
  assign ReadShiftM = ReadRawM >> {AddrLsbM, 3'b000};

  always_comb
    case (Funct3M)
      3'b000:  ReadDataM = {{24{ReadShiftM[7]}},  ReadShiftM[7:0]};   // lb
      3'b001:  ReadDataM = {{16{ReadShiftM[15]}}, ReadShiftM[15:0]};  // lh
      3'b100:  ReadDataM = {24'b0, ReadShiftM[7:0]};                  // lbu
      3'b101:  ReadDataM = {16'b0, ReadShiftM[15:0]};                 // lhu
      default: ReadDataM = ReadShiftM;                                // lw
    endcase
```

![`lw` and `lb` from the same word at `0x400`.](img/lsu-load.pdf){width=85%}

The table below follows a `lw` and a `lb` from the same word through these steps.

| Signal | `lw x1, 0x400(x0)` | `lb x1, 0x402(x0)` |
|---|---|---|
| `ObiAddrM` | `0x400` | `0x400` |
| `AddrLsbM` | `0` | `2` |
| `ObiBeM` | `1111` | `0100` |
| `ReadRawM` | `0xA1B2C3D4` | `0xA1B2C3D4` |
| `ReadShiftM` | `0xA1B2C3D4` | `0x0000A1B2` |
| `ReadDataM` | `0xA1B2C3D4` | `0xFFFFFFB2` |

## Forwarding and outputs

Finally, the LSU produces the value it forwards to Execute and the register write signal for Writeback.

```systemverilog
  assign ForwardDataM = (ResultSrcM == RESULT_MEM) ? ReadDataM : ALUResultM;
  assign RegWriteM    = RegWriteMReg & ValidMReg;
```

The value `ForwardDataM` is the real result of the Memory stage, which for a load is the loaded data. The signal `RegWriteM` is qualified with the valid bit, because a bubble must never look as if it writes a register.
