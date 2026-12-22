# HIPV SoC platform and memory-mapped I/O

## A platform for learning

The HIPV SoC follows the idea of the FPro platform by P. P. Chu, which was used in earlier years of the course. Like FPro, it is simple, so it is easy to use and understand. It is portable, written in plain SystemVerilog without vendor IP. It is functional, since it runs real programs. Above all, it is educational, built to be read. It differs from FPro in three respects. The processor is our own HIPV core instead of MicroBlaze, the bus is OBI instead of the FPro bus, and the interconnect is a crossbar. The target is the Nexys A7 board with an xc7a100t FPGA, running at 50 MHz.

![The HIPV SoC. The core has two OBI master ports, the crossbar connects them to five slaves.](img/hipv-soc.pdf)

The parts of the platform are summarized in the table below.

| Part | What it is |
|---|---|
| Processor | `hipv_core`, RV32I, two OBI masters (instruction, data) |
| Interconnect | `obi_xbar`: decoders, arbiters, response routing |
| Memory | one RAM seen through two windows (code and data) |
| Peripherals | UART, timer, GPIO |

The top level, `hipv_soc`, is purely structural, like `hipv_core`. Its ports are the clock, the reset and the pins of the peripherals.

## Memory-mapped I/O

RV32I has no I/O instructions, only loads and stores. The SoC therefore uses memory-mapped I/O (MMIO), in which devices and memory share one address space. Software reads a device register with a load and writes it with a store. From the point of view of the processor, a device is a set of registers, each with its own address and function, such as data, control or status. The interconnect decides from the address which device answers. The address map of the HIPV SoC is given in the table below.

| Slave | Base | Size |
|---|---|---|
| IMEM window | `0x0000_0000` | 64 KiB |
| DMEM window | `0x1000_0000` | 64 KiB |
| UART | `0x2000_0000` | 4 KiB |
| Timer | `0x2000_1000` | 4 KiB |
| GPIO | `0x2000_2000` | 4 KiB |

The program starts at `0x0000_0000`, the reset value of the PC. All regions have a power-of-two size and are naturally aligned, which makes address decoding simple. An address that lies outside every region causes a decode error.

## Accessing a device from software

In C, a device register is accessed through a pointer to a fixed address. The following code writes the value `0xA5` to the GPIO outputs.

```c
#define REG32(addr)  (*(volatile uint32_t *)(addr))
#define GPIO_BASE    0x20002000u
#define GPIO_OUT     REG32(GPIO_BASE + 0x00)

GPIO_OUT = 0xA5;          // a store to 0x2000_2000
```

The compiler turns the assignment into a store, as the following assembly shows.

```
lui  x10, 0x20002         # x10 = 0x2000_2000
addi x5,  x0, 0xA5
sw   x5,  0(x10)          # the crossbar sends it to the GPIO
```

The qualifier `volatile` is essential. It tells the compiler that every access must actually happen, in program order, and may not be removed or merged with another access.

## From a store to a register

Let us follow the instruction `sw t0, 0(t1)`, with `t1 = 0x2000_2000`, from the core to the GPIO register. First, the LSU starts an OBI write on the data port. The decoder in the crossbar recognizes the address `0x2000_2xxx` and selects `SLAVE_GPIO`. The arbiter in the crossbar finds the GPIO free, so the data master wins. The GPIO accepts the address phase, writes its register and answers. Finally, the crossbar routes `rvalid` back to the core, and the LSU retires the store. The decoder, the arbiter and the routing of the response are part of the crossbar, described in the next chapter, while the behavior of the GPIO is described in the chapter after that.

## Comparison with FPro

The table below compares the HIPV SoC with the FPro platform.

| | FPro bus | HIPV SoC |
|---|---|---|
| Address | 21 bits, split in fields | full 32-bit core address |
| I/O space | 64 slots of 32 registers | regions of any power-of-two size |
| Access time | fixed, one cycle | as long as the slave needs (`gnt`, `rvalid`) |
| Interconnect | decoder and mux | crossbar with arbitration |

## What the platform does not have yet

The platform is deliberately minimal. It has no traps, interrupts or control and status registers, so `ecall` and `ebreak` decode as nops. The signal `TimerOverflow` is brought out of the SoC, but nothing uses it yet. There is no bus error path either, so a decode error simply returns zero.
