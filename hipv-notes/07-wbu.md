# Writeback unit (WBU)

- Last stage: the instruction **retires** here
- Simplest stage: no memory, no FSM, no computation
- One job: write the result into the register file, **if** there is one
  - ALU result, loaded data, or `PC + 4`, or nothing at all

![The WBU: valid bit, M/W registers, result multiplexer and the gate that qualifies `RegWriteW`.](img/wbu.pdf){width=85%}

## Handshake and registers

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

- `ReadyW = 1`: the last stage has nobody to wait for

## Writeback logic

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

- `RegWriteW` is qualified with `ValidW`: after a bubble the registers still
  hold the **old** instruction, which must not be written twice
- Outputs go back to the register file in the IDU (`WE3`, `A3`, `WD3`)
  and to forwarding in the IEU (`FWD_WB`)
