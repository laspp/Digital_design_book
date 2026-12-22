# Instruction fetch unit (IFU)

## Introduction

Before an instruction can execute, it must be fetched from memory, and the program counter (PC) says which instruction to fetch. The instruction fetch unit (IFU) is responsible for this task. It needs two registers, one for the PC and one for the fetched instruction, an adder that computes `PC + 4`, and a multiplexer that chooses whether the next PC is the sequential address or a jump target. It also needs a port to instruction memory, which in HIPV is an OBI port, and a controller that steers all these parts.

## Interface

The interface of the IFU is summarized in the table below.

| Group | Signals |
|---|---|
| Handshake with Decode | `ValidF` (out), `ReadyD` (in) |
| Redirect from Execute | `PCSrcE`, `PCTargetE` (in) |
| Stage outputs | `InstrF`, `PCF`, `PCPlus4F` (out) |
| Instruction memory (OBI) | `ObiReqF`, `ObiAddrF` (out), `ObiGntF`, `ObiRvalidF`, `ObiRdataF` (in) |

The signal `ValidF` says that the bits on `InstrF` are a fetched instruction and not leftovers, and `ReadyD` says that Decode can accept a new instruction. The redirect from Execute consists of `PCSrcE`, a one-cycle pulse that equals 1 for a jump or a taken branch, and `PCTargetE`, the 32-bit target address. The outputs `PCF` and `PCPlus4F` travel down the pipeline together with the instruction, because later stages need them for branch targets, for `jal` and `jalr`, and for `auipc`.

![Handshake between the IFU and Decode. `I0` waits while Decode is busy and is transferred in cycle 6, where both signals are high.](img/ifu_handshake.pdf)

The OBI protocol is described in full in Part III. For now, a simplified view of a read is enough. In the address phase the IFU holds `ObiReqF` and `ObiAddrF` until the memory answers with `ObiGntF`. In the response phase, at least one cycle later, `ObiRvalidF` marks the cycle in which `ObiRdataF` holds the instruction. The memory decides when each phase ends, and both can take any number of cycles.

![Two read transactions on the instruction port.](img/ifu_obi.pdf)

## Datapath

The datapath of the IFU, shown in the figure below, consists of the PC loop, the instruction register and the controller.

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

In the PC loop, `pcmux` selects the next PC and `pcreg` holds it, enabled by `PCEnF`. The instruction register `instrreg` is enabled by `InstrEnF`. The reset value of the PC is `0x0000_0000`, so the program starts at this address.

## The IFU controller

The controller has three tasks. It drives the enables `PCEnF` and `InstrEnF`, it issues memory requests with `ObiReqF`, and it tells Decode with `ValidF` that an instruction is ready. A controller is needed because a fetch takes several cycles, during which the IFU must watch `ObiGntF` and `ObiRvalidF`. A jump restarts the fetch and may make an instruction that is already in flight useless. Finally, Decode may not be ready, in which case the IFU must freeze until it is.

### States

The controller has three states, shown in the state diagram below. In `REQUEST` it issues the fetch and waits for the grant. In `WAIT_RESP` it waits for the instruction to arrive. In `DONE` it holds the instruction until Decode takes it.

![The IFU controller as a state diagram.](img/ifuctrl-fsm.pdf){width=60%}

### The discard flag

One situation needs special care: a jump that arrives while a request has been granted but not yet answered. The response will come, and it will hold the wrong instruction. The signal `PCSrcE` lasts only one cycle, while the response may come many cycles later, so the controller must remember the jump. It does so in a flag, `DiscardF`, which is set on `PCSrcE` while a transaction is outstanding and cleared when the stale response arrives and is dropped. The ASM chart below shows how the flag is updated.

![ASM chart of the IFU controller, with the updates of `DiscardF`.](img/ifuctrl-asm.pdf){width=80%}

### The controller in SystemVerilog

The controller is written as an FSM with an `always_comb` block for the next state and continuous assignments for the outputs.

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

The output `ObiReqF` is a Moore output, which depends only on the state, while the others are Mealy outputs. The signal `InstrEnF` stores the instruction only if it is not stale. The signal `ValidF` never offers an instruction in the cycle of a jump. The signal `PCEnF` advances the PC when Decode takes the instruction or when a jump occurs. The two figures below show an ordinary fetch and a redirect during an outstanding transaction.

![Two fetches. `PCEnF` rises only when Decode takes the instruction.](img/ifu_fetch.pdf)

![A redirect while a transaction is outstanding. The response for the old PC arrives in cycle 4 and is dropped.](img/ifu_discard.pdf)

## Summary

The datapath of the IFU consists of the PC loop and the instruction register, both built from generic blocks, and its controller needs only three states and one discard flag. With this design the IFU fetches at most one instruction every three cycles, even with an ideal memory. This is a deliberate simplification: we make the core correct first and fast later.
