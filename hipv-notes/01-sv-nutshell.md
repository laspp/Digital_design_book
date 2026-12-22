# SystemVerilog for the HIPV SoC

This chapter is a short refresher. It collects only the parts of SystemVerilog that appear in the HIPV RTL, so that the reader can follow the code in the later chapters. A full treatment of the language is given in the lab and in the references.

## Why a hardware description language

A modern system on chip contains millions of gates, and drawing them one by one does not scale. Instead, we use a hardware description language (HDL), which describes the structure and the behavior of a digital system as text. Tools then turn this text either into hardware, which is called synthesis, or into a running model, which is called simulation.

Verilog was introduced in 1984, both for modeling hardware and for writing testbenches. SystemVerilog, standardized as IEEE 1800, extends Verilog-2005 with new modeling and verification features. In this course we use only its synthesizable subset, and we write all designs at the register transfer level (RTL), where a circuit is described as registers connected by combinational logic.

## Modules, ports and signals

The basic unit of a SystemVerilog description is the module. The keywords `module` and `endmodule` enclose the description, and every port of the module has a direction, a type and a name. The following module computes y = a·b + c.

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

Modules can instantiate other modules, which gives a design its hierarchy. All signals in HIPV use the type `logic`. It is a four-state type, whose values are listed in the table below, and a signal of this type may have only one driver.

| Value | Meaning |
|---|---|
| `0`, `1` | logic low, logic high |
| `X` | unknown, or two conflicting drivers |
| `Z` | high impedance, nothing drives the signal |

## Vectors and constants

A signal of more than one bit is declared as a vector. The range in the declaration gives the index of the most significant bit first, and a part select picks out a group of bits. Constants are written as size, apostrophe, base and value.

```systemverilog
logic [31:0] Instr;     // 32-bit vector, bit 31 is the MSB
Instr[6:0]              // part select: the opcode
4'b1010   8'hA   8'd10  // size ' base value
```

We always give the size of a constant, because a bare `10` is a 32-bit signed number, which can silently change the width of an expression. Underscores inside a constant are ignored, which makes long values easier to read, as in `32'h2000_2000`.

## Continuous assignment and operators

The statement `assign y = expr;` models combinational logic. It is evaluated continuously, and the order of the lines in which assignments are written does not matter. A continuous assignment is therefore best thought of as a wire, not as a statement that runs once. Two `assign` statements that drive the same net correspond to two outputs shorted together, and the net takes the value `X`.

The operators of SystemVerilog are summarized in the table below, together with the width of their result.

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

The most common beginner error is to confuse `&` with `&&`. The first operates bit by bit, while the second treats its operands as true or false. Concatenation can also be used on the left side of an assignment, where it splits a vector into several signals. HIPV uses this to unpack the control word of the decoder.

```systemverilog
assign {RegWriteD, ImmSrcD, ALUSrcAD, ALUSrcBD, MemWriteD, ResultSrcD,
        BranchD, JumpD, JalrD, ALUOpD} = ControlsD;
```

## Procedural blocks

Combinational logic that is easier to describe with `if` and `case` statements is written in an `always_comb` block. Every output of such a block must receive a value on every path through the block, otherwise the synthesis tool infers a latch. The simplest way to guarantee this is to assign default values at the top of the block.

Registers are described in an `always_ff @(posedge clk)` block with the nonblocking assignment `<=`. Because all registers sample their inputs at the same clock edge, the order of the assignments inside the block does not matter. The following module is the register used throughout HIPV.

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

The module `flopenr`, a flip-flop with enable and synchronous reset, is the single register primitive of HIPV. Every pipeline register, every valid bit and every peripheral register is a `flopenr`. When `en` is 1 the register updates, and when it is 0 the register holds its value. The parameter `WIDTH` lets one description serve for any width, so a 32-bit program counter is simply `flopenr #(32) pcreg(...)`.

## Generic blocks of HIPV

Besides `flopenr`, HIPV uses a handful of other generic blocks, among them the two-input multiplexer and the adder shown below. The set is completed by `mux3`, a multiplexer with two select bits, and `counter`.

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

The datapaths of all five pipeline stages are built from these few blocks. There are two reasons for this. Each block is verified once and then reused, and a stage built from them reads like its block diagram, which makes the RTL much easier to follow.

## Finite state machines

A finite state machine (FSM) consists of three parts: the state register, the next-state logic and the output logic. In SystemVerilog the states are declared as an enumerated type, and the state register is an ordinary `always_ff` block.

```systemverilog
typedef enum logic [1:0] {REQUEST, WAIT_RESP, DONE} statetype;
statetype State, NextState;

always_ff @(posedge clk)
  if (reset) State <= REQUEST;
  else       State <= NextState;
```

We distinguish two kinds of outputs. A Moore output depends only on the state. A Mealy output depends on the state and on the inputs, so it reacts to an input in the same cycle. HIPV uses FSMs in the instruction fetch unit, the load/store unit, the memory port and the UART.

## Packages and generate loops

A `package` provides one place for constants that are shared by several modules. A module imports the package and can then use its constants directly.

```systemverilog
package hipv_pkg;
  localparam logic [6:0] OP_RTYPE = 7'b0110011;
  ...
endpackage

module idudec (...);
  import hipv_pkg::*;
```

A `generate for` loop copies hardware at elaboration, once for every value of the loop index.

```systemverilog
genvar m;
generate
  for (m = 0; m < NUM_MASTERS; m++) begin : gen_decode
    obi_decoder dec(.Addr(MAddr[m*32 +: 32]), .SlaveSel(SlaveSel[m]),
                    .DecErr(DecErr[m]));
  end
endgenerate
```

The loop variable is declared as a `genvar`. It exists only during elaboration and is not a signal. The expression `[m*32 +: 32]` is an indexed part select, which selects 32 bits starting at bit `m*32`. HIPV uses generate loops in the crossbar, where the amount of hardware grows with the number of masters and slaves.
