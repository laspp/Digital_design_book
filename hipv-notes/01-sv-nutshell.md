# SystemVerilog for the HIPV SoC

This chapter is a short refresher. It collects only the parts of
SystemVerilog that appear in the HIPV RTL. A full treatment of the language
is given in the lab and in the references.

## Why a hardware description language

- A modern SoC has millions of gates: drawing them one by one does not scale
- **HDL**: describes structure and behaviour of a digital system as text
- Tools turn the text into hardware (**synthesis**) or into a running model
  (**simulation**)
- **Verilog** (1984) introduced for modelling and for testbenches
- **SystemVerilog** (IEEE 1800) extends Verilog-2005 with new modelling and
  verification features
- We use a **synthesizable subset**, written at the register-transfer level
  (RTL)

## Modules, ports and signals

```systemverilog
module and_or (
    input  logic a, b, c,
    output logic y
);
  logic t;
  assign t = a & b;
  assign y = t | c;
endmodule
```

- `module` ... `endmodule` encloses the description
- Every port has a **direction**, a **type** and a **name**
- Modules instantiate other modules: **hierarchy**
- `logic`: four-state type, used for all signals in HIPV, **one driver only**

| Value | Meaning |
|---|---|
| `0`, `1` | logic low, logic high |
| `X` | unknown, or two conflicting drivers |
| `Z` | high impedance, nothing drives the signal |

## Vectors and constants

```systemverilog
logic [31:0] Instr;     // 32-bit vector, bit 31 is the MSB
Instr[6:0]              // part select: the opcode
4'b1010   8'hA   8'd10  // size ' base value
```

- Always give a **size**: a bare `10` is a 32-bit signed number
- Underscores are ignored: `32'h2000_2000`

## Continuous assignment and operators

- `assign y = expr;` models **combinational logic**
  - evaluated continuously, order of the lines does not matter
  - it is a wire, not a statement that runs once
- Two `assign`s to one net: two outputs shorted together, value `X`

| Family | Operators | Result width |
|---|---|---|
| Arithmetic | `+ - *` | operands |
| Bitwise | & \| ^ ~ | operands |
| Reduction | &a \|a ^a | 1 bit |
| Logical | && \|\| ! | 1 bit |
| Relational | `== != < >=` | 1 bit |
| Shift | `<< >> >>>` | left operand |
| Conditional | `s ? a : b` | branches |
| Concatenation | `{a, b}`, `{n{a}}` | sum of parts |

- `&` versus `&&`: bit by bit versus true/false, the most common beginner error
- Concatenation on the **left** side splits a vector into several signals.
  HIPV uses this for the control word of the decoder:

```systemverilog
assign {RegWriteD, ImmSrcD, ALUSrcAD, ALUSrcBD, MemWriteD, ResultSrcD,
        BranchD, JumpD, JalrD, ALUOpD} = ControlsD;
```

## Procedural blocks

- `always_comb`: combinational logic described with `if` and `case`
  - every output must get a value on **every** path, else a latch appears
  - give **defaults** at the top of the block
- `always_ff @(posedge clk)`: registers
  - use **nonblocking** assignment `<=`
  - all registers sample at the same edge, so the order does not matter

```systemverilog
module flopenr #(parameter WIDTH = 8) (
  input  logic             clk, reset, en,
  input  logic [WIDTH-1:0] D,
  output logic [WIDTH-1:0] Q);

  always_ff @(posedge clk)
    if (reset) Q <= '0;
    else if (en) Q <= D;
endmodule
```

- `flopenr` (flip-flop with **en**able and synchronous **r**eset) is the
  single register primitive of HIPV
  - every pipeline register, valid bit and peripheral register is a
    `flopenr`
  - `en = 1`: **update**, `en = 0`: **hold**
- `parameter WIDTH`: one description, any width, `flopenr #(32) pcreg(...)`

## Generic blocks of HIPV

```systemverilog
module mux2 #(parameter WIDTH = 8) (
  input  logic [WIDTH-1:0] D0, D1,
  input  logic             S,
  output logic [WIDTH-1:0] Y);
  assign Y = S ? D1 : D0;
endmodule

module adder #(parameter WIDTH = 8) (
  input  logic [WIDTH-1:0] A, B,
  output logic [WIDTH-1:0] Y);
  assign Y = A + B;
endmodule
```

- Also `mux3` (two select bits) and `counter`
- The datapaths of all five stages are built from these few blocks
- Why: each block is verified once, and a stage reads like its block diagram

## Finite state machines

- Three parts: **state register**, **next-state logic**, **output logic**
- States as an enumerated type:

```systemverilog
typedef enum logic [1:0] {REQUEST, WAIT_RESP, DONE} statetype;
statetype State, NextState;

always_ff @(posedge clk)
  if (reset) State <= REQUEST;
  else       State <= NextState;
```

- **Moore** output: depends only on the state
- **Mealy** output: depends on the state **and** the inputs, reacts in the
  same cycle
- HIPV uses FSMs in the IFU, the LSU, the memory port and the UART

## Packages and generate loops

- `package`: one place for constants shared by several modules

```systemverilog
package hipv_pkg;
  localparam logic [6:0] OP_RTYPE = 7'b0110011;
  ...
endpackage

module idudec (...);
  import hipv_pkg::*;
```

- `generate for`: copies hardware at **elaboration**, once per index

```systemverilog
genvar m;
generate
  for (m = 0; m < NUM_MASTERS; m++) begin : gen_decode
    obi_decoder dec(.Addr(MAddr[m*32 +: 32]), .SlaveSel(SlaveSel[m]),
                    .DecErr(DecErr[m]));
  end
endgenerate
```

- `genvar` exists only at elaboration, it is not a signal
- `[m*32 +: 32]`: **indexed part select**, 32 bits starting at bit `m*32`
- Used in the crossbar, where the hardware grows with the number of masters
  and slaves
