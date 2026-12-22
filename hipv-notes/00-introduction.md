# Preface {-}

These notes cover the part of the course Digital Design in which we build
a complete RISC-V system on chip, the **HIPV SoC**, and run it on an FPGA.
The notes follow the lectures week by week: a short refresher on
SystemVerilog, then the five stages of the HIPV core, and finally the
system around it, from the OBI bus and the crossbar to the peripherals and
the memory.

**Note to students**

- These notes are intended solely for educational purposes.
- They are not a replacement for attending lectures or consulting
  textbooks, but rather a complementary resource to support your learning.
- The notes are written as compact bullet points. The reasoning behind a
  design choice is spelled out where it matters, the rest is left for the
  lectures and the lab.
- All RTL shown here is taken from the HIPV-SoC source tree
  (<https://github.com/RatkoFri/HIPV-SoC>). Code listings are shortened
  where lines repeat, marked with `...`.

**What you need to know beforehand**

- Boolean algebra, combinational and sequential logic
- The RV32I instruction set at the level of an introductory computer
  architecture course: formats, registers, loads and stores, branches
- Basic C

**Naming conventions in the RTL**

- Signals use `CamelCase`, with a suffix that names the pipeline stage
  that **produces** the signal: `PCF` (Fetch), `InstrD` (Decode),
  `ALUResultE` (Execute), `ReadDataM` (Memory), `ResultW` (Writeback).
- Registers built from the generic enabled flip-flop `flopenr` carry the
  suffix `reg` in their instance name: `pcreg`, `instrreg`, `validreg`.
- Signals that come out of a register inside a stage, and are not yet the
  stage output, end in `Reg` or `Q`: `ValidDReg`, `AddrQ`.
