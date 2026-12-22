# Writeback unit (WBU)

The last stage of the pipeline is where an instruction retires. The writeback unit (WBU) is the simplest stage of the core: it has no memory access, no FSM and no computation. Its only job is to write the result of the instruction into the register file, if the instruction has a result. The result can be the ALU result, the loaded data or `PC + 4`, and some instructions write nothing at all.

![The WBU: valid bit, M/W registers, result multiplexer and the gate that qualifies `RegWriteW`.](img/wbu.pdf){width=85%}

## Handshake and registers

Because it is the last stage, the WBU has nobody to wait for, so its ready signal is permanently 1 and Writeback never stalls.

```systemverilog
  assign ReadyW = 1'b1;              // writeback never stalls
  assign EnMW   = ValidM & ReadyW;

  always_ff @(posedge clk)
    if (reset) ValidW <= 1'b0;
    else ValidW <= EnMW;

  flopenr #(32) alureg    (... .en(EnMW), .D(ALUResultM), .Q(ALUResultW));
  flopenr #(32) rdatareg  (... .en(EnMW), .D(ReadDataM),  .Q(ReadDataW));
  flopenr #(32) pcplus4reg(... .en(EnMW), .D(PCPlus4M),   .Q(PCPlus4W));
  flopenr #(8)  ctrlreg   (... .en(EnMW), .D({RegWriteM, RdM, ResultSrcM}),
                                          .Q({RegWriteWReg, RdW, ResultSrcW}));
```

## Writeback logic

A three-input multiplexer selects the result according to `ResultSrcW`, and the register write signal is qualified with the valid bit.

```systemverilog
  mux3 #(32) resultmux(.D0(ALUResultW), .D1(ReadDataW), .D2(PCPlus4W),
                       .S(ResultSrcW), .Y(ResultW));
  assign RegWriteW = RegWriteWReg & ValidW;
```

| `ResultSrcW` | `ResultW` | Instructions |
|---|---|---|
| `RESULT_ALU` | `ALUResultW` | ALU, `lui`, `auipc` |
| `RESULT_MEM` | `ReadDataW` | loads |
| `RESULT_PC4` | `PCPlus4W` | `jal`, `jalr` |

The qualification of `RegWriteW` with `ValidW` matters. After a bubble, the M/W registers still hold the old instruction, which must not be written into the register file a second time. The outputs of the WBU go back to the register file in the IDU, as its write port (`WE3`, `A3`, `WD3`), and to the forwarding logic in the IEU, as the source `FWD_WB`.
