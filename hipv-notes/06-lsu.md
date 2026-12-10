# Load/store unit (LSU)

## Introduction

- Fourth stage, the **Memory stage**
- Same building blocks as before: handshake, pipeline registers, FSM
- Job: memory access for **loads and stores** over OBI
  - unlike the IFU, it also **writes**
  - every other instruction **passes through** in one cycle
  - forwards its result **back to Execute**

| Group | Signals |
|---|---|
| Handshake with Execute | `ValidE` (in), `ReadyM` (out) |
| Handshake with Writeback | `ValidM` (out), `ReadyW` (in) |
| To Writeback | `ALUResultM`, `ReadDataM`, `PCPlus4M`, `RdM`, `RegWriteM`, `ResultSrcM` |
| Forwarding | `ForwardDataM` |
| Data memory (OBI) | `ObiReqM`, `ObiAddrM`, `ObiWeM`, `ObiBeM`, `ObiWdataM` (out), `ObiGntM`, `ObiRvalidM`, `ObiRdataM` (in) |

![The LSU: handshake and valid bit, E/M registers, controller `lsuctrl`, OBI signals, read path and forwarding multiplexer.](img/lsu.pdf)

## Handshake: hold the stage until memory is done

```systemverilog
  assign MemOpM = MemWriteM | (ResultSrcM == RESULT_MEM);   // store or load
  assign ValidM = ValidMReg & (~MemOpM | DoneM);
  assign ReadyM = ~ValidMReg | (ValidM & ReadyW);
  assign EnEM   = ValidE & ReadyM;
```

- `ValidM`: a non-memory instruction is valid **at once**, a load or store
  only when its transaction is **done**
- `ReadyM = 0` while a load waits: Execute, Decode and Fetch **stall**
  behind it by back-pressure, no central stall logic

## Controller `lsuctrl`

- A transaction lasts **several cycles**, so the LSU must remember where it is
- Simpler than `ifuctrl`: an instruction in M always completes, no discard

![The LSU controller.](img/lsuctrl-fsm.pdf){width=60%}

- `IDLE`: `MemReqM & ObiGntM` goes to `WAIT_RESP`
- `WAIT_RESP`: `ObiRvalidM` goes to `DONE`
- `DONE`: `ReadyW` goes to `IDLE`

```systemverilog
  assign ObiReqM  = (State == IDLE) & MemReqM;        // Mealy
  assign CaptureM = (State == WAIT_RESP) & ObiRvalidM; // Mealy
  assign DoneM    = (State == DONE);                  // Moore
```

![A load, a non-memory instruction and a store in the Memory stage.](img/lsu_access.pdf)

- A load or store takes at least **3 cycles** in M

## Address, byte enables, write data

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

- Memory is accessed in **whole words**
- **Byte enables** say which of the 4 bytes are meant, the **shift** puts the
  data into the right lane
- Misaligned accesses are not supported

## Load data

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

| Signal | `lw x1, 0x400(x0)` | `lb x1, 0x402(x0)` |
|---|---|---|
| `ObiAddrM` | `0x400` | `0x400` |
| `AddrLsbM` | `0` | `2` |
| `ObiBeM` | `1111` | `0100` |
| `ReadRawM` | `0xA1B2C3D4` | `0xA1B2C3D4` |
| `ReadShiftM` | `0xA1B2C3D4` | `0x0000A1B2` |
| `ReadDataM` | `0xA1B2C3D4` | `0xFFFFFFB2` |

## Forwarding and outputs

```systemverilog
  assign ForwardDataM = (ResultSrcM == RESULT_MEM) ? ReadDataM : ALUResultM;
  assign RegWriteM    = RegWriteMReg & ValidMReg;
```

- `ForwardDataM`: the **real** result of M, load data for a load
- `RegWriteM`: a bubble must never look like it writes a register
