# Instruction fetch unit (IFU)

## Introduction

- Before an instruction executes it must be **fetched** from memory
- The **program counter** (PC) says which instruction to fetch
- What the IFU needs:
  - two registers: the PC and the fetched instruction
  - an adder: `PC + 4`
  - a multiplexer: next PC is sequential or a jump target
  - a port to instruction memory (OBI)
  - a controller that steers it all

## Interface

| Group | Signals |
|---|---|
| Handshake with Decode | `ValidF` (out), `ReadyD` (in) |
| Redirect from Execute | `PCSrcE`, `PCTargetE` (in) |
| Stage outputs | `InstrF`, `PCF`, `PCPlus4F` (out) |
| Instruction memory (OBI) | `ObiReqF`, `ObiAddrF` (out), `ObiGntF`, `ObiRvalidF`, `ObiRdataF` (in) |

- `ValidF`: the bits on `InstrF` are a fetched instruction, not leftovers
- `ReadyD`: Decode can accept a new instruction
- `PCSrcE`: 1 = jump or taken branch, a **one-cycle pulse** from Execute
- `PCTargetE`: the 32-bit target address
- `PCF`, `PCPlus4F` travel down the pipeline: branch targets, `jal`/`jalr`,
  `auipc`

![Handshake between the IFU and Decode. `I0` waits while Decode is busy and is transferred in cycle 6, where both signals are high.](img/ifu_handshake.pdf)

**OBI read, simplified** (the full protocol follows in Part III)

- **Address phase**: hold `ObiReqF` and `ObiAddrF` until `ObiGntF`
- **Response phase**: `ObiRvalidF` marks the cycle in which `ObiRdataF`
  holds the instruction, at least one cycle later
- The memory decides when: both phases can take any number of cycles

![Two read transactions on the instruction port.](img/ifu_obi.pdf)

## Datapath

![The IFU: the PC loop (`pcmux`, `pcreg`, `pcadd4`), the instruction register (`instrreg`) and the controller (`ifuctrl`).](img/ifu.pdf){width=85%}

```systemverilog
  ifuctrl ctrl(.clk(clk), .reset(reset), .ObiGntF(ObiGntF),
               .ObiRvalidF(ObiRvalidF), .ReadyD(ReadyD),
               .PCSrcE(PCSrcE), .ObiReqF(ObiReqF), .PCEnF(PCEnF),
               .InstrEnF(InstrEnF), .ValidF(ValidF));

  mux2 #(32)    pcmux(.D0(PCPlus4F), .D1(PCTargetE), .S(PCSrcE), .Y(PCNextF));
  flopenr #(32) pcreg(.clk(clk), .reset(reset), .en(PCEnF), .D(PCNextF), .Q(PCF));
  adder #(32)   pcadd4(.A(PCF), .B(32'd4), .Y(PCPlus4F));
  flopenr #(32) instrreg(.clk(clk), .reset(reset), .en(InstrEnF),
                         .D(ObiRdataF), .Q(InstrF));

  assign ObiAddrF = PCF;
```

- **PC loop**: `pcmux` selects the next PC, `pcreg` holds it (enable `PCEnF`)
- **Instruction register**: `instrreg` (enable `InstrEnF`)
- Reset value of the PC is `0x0000_0000`: the program starts there

## The IFU controller

- Three tasks:
  1. drive the enables `PCEnF` and `InstrEnF`
  2. issue memory requests, `ObiReqF`
  3. tell Decode that an instruction is ready, `ValidF`
- Why a controller at all?
  - a fetch takes **several cycles**: it must watch `ObiGntF` and `ObiRvalidF`
  - a **jump** restarts the fetch and may make an instruction in flight useless
  - Decode may **not be ready**: freeze until it is

### States

![The IFU controller as a state diagram.](img/ifuctrl-fsm.pdf){width=60%}

- `REQUEST`: issue the fetch, wait for the grant
- `WAIT_RESP`: wait for the instruction to arrive
- `DONE`: hold the instruction until Decode takes it

### The discard flag

- Problem: a jump arrives while a request is **granted but not answered**
  - the response *will* come and it holds the **wrong** instruction
  - `PCSrcE` lasts one cycle, the response may come many cycles later
- Solution: remember it in a flag, `DiscardF`
  - **set** on `PCSrcE` while a transaction is outstanding
  - **cleared** when the stale response arrives and is dropped

![ASM chart of the IFU controller, with the updates of `DiscardF`.](img/ifuctrl-asm.pdf){width=80%}

### The controller in SystemVerilog

```systemverilog
  always_comb begin
    NextState    = State;  // defaults: hold
    NextDiscardF = DiscardF;
    case (State)
      REQUEST:   begin NextState    = ObiGntF ? WAIT_RESP : REQUEST;
                       NextDiscardF = ObiGntF & PCSrcE; end
      WAIT_RESP: if (ObiRvalidF) begin
                   NextState    = (DiscardF | PCSrcE) ? REQUEST : DONE;
                   NextDiscardF = 1'b0;
                 end else NextDiscardF = DiscardF | PCSrcE;
      DONE:      if (PCSrcE | ReadyD) NextState = REQUEST;
      default:   NextState = REQUEST;
    endcase
  end

  assign ObiReqF  = (State == REQUEST);                                  // Moore
  assign PCEnF    = PCSrcE | ((State == DONE) & ReadyD);                 // Mealy
  assign InstrEnF = (State == WAIT_RESP) & ObiRvalidF & ~DiscardF & ~PCSrcE;
  assign ValidF   = (State == DONE) & ~PCSrcE;
```

- `InstrEnF`: store the instruction only if it is not stale
- `ValidF`: never offer an instruction in the cycle of a jump
- `PCEnF`: advance the PC when Decode takes the instruction, or on a jump

![Two fetches. `PCEnF` rises only when Decode takes the instruction.](img/ifu_fetch.pdf)

![A redirect while a transaction is outstanding. The response for the old PC arrives in cycle 4 and is dropped.](img/ifu_discard.pdf)

## Summary

- Datapath: PC loop and instruction register from generic blocks
- Controller: 3 states and 1 discard flag
- At most **one instruction every 3 cycles**, even with an ideal memory.
  A deliberate simplification: correct first, fast later.
