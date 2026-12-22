# Introduction {-}

These notes cover the part of the course Digital Design in which we build a complete RISC-V system on chip, the HIPV SoC, and run it on an FPGA. They follow the lectures week by week and are divided into three parts.

The first part is a short refresher on SystemVerilog. It collects only the constructs that appear in the HIPV RTL, so that the reader can follow the code in the later chapters without a separate language manual at hand.

The second part describes the HIPV core, a five-stage RV32I pipeline. We first introduce the pipeline and the valid/ready handshake that connects its stages, and then go through the stages one by one: instruction fetch, decode, execute, the load/store unit and writeback. The part closes with the hazard unit and the top level of the core.

The third part describes the system around the core. We start with the general question of how the components of a system on chip communicate, then introduce the OBI protocol and the HIPV platform with its memory-mapped peripherals. The following chapters describe the crossbar that connects the two master ports of the core to the slaves, the peripherals themselves (GPIO, timer and UART), and finally the memory. An appendix collects the address map and the register maps of all peripherals in one place.

The notes are intended solely for educational purposes. They are not a replacement for attending the lectures or for consulting textbooks, but a complementary resource that supports learning. We explain the reasoning behind a design choice wherever it matters, and leave the practical work for the lectures and the lab.

All RTL shown in the notes is taken from the HIPV-SoC source tree, <https://github.com/RatkoFri/HIPV-SoC>. Code listings are shortened where lines repeat, and the omitted lines are marked with `...`.

The reader is expected to know Boolean algebra and the basics of combinational and sequential logic, as well as the RV32I instruction set at the level of an introductory computer architecture course: the instruction formats, the registers, loads and stores, and branches. Some familiarity with C is useful for the driver code in the last chapters.

The RTL follows a few naming conventions, and knowing them makes the code much easier to read. Signals use `CamelCase` with a suffix that names the pipeline stage that produces the signal, for example `PCF` in Fetch, `InstrD` in Decode, `ALUResultE` in Execute, `ReadDataM` in Memory and `ResultW` in Writeback. Registers built from the generic enabled flip-flop `flopenr` carry the suffix `reg` in their instance name, such as `pcreg`, `instrreg` or `validreg`. Signals that come out of a register inside a stage, and are not yet the output of that stage, end in `Reg` or `Q`, such as `ValidDReg` or `AddrQ`.
