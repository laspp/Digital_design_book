# HIPV SoC platform and memory-mapped I/O

## A platform for learning

- Follows the idea of the **FPRO** platform (P. P. Chu) used in earlier
  years of the course:
  - *simple*, easy to use and understand
  - *portable*, plain SystemVerilog, no vendor IP
  - *functional*, runs real programs
  - *educational*, built to be read
- Differences to FPRO:
  - the processor is **our own HIPV core**, not MicroBlaze
  - the bus is **OBI**, not the FPRO bus
  - the interconnect is a **crossbar**
- Target: Nexys A7 board (xc7a100t), 50 MHz

![The HIPV SoC. The core has two OBI master ports, the crossbar connects them to five slaves.](img/hipv-soc.pdf)

| Part | What it is |
|---|---|
| Processor | `hipv_core`, RV32I, two OBI masters (instruction, data) |
| Interconnect | `obi_xbar`: decoders, arbiters, response routing |
| Memory | one RAM seen through two windows (code and data) |
| Peripherals | UART, timer, GPIO |

- Top level `hipv_soc` is **purely structural**, like `hipv_core`
- Ports: clock, reset and the pins of the peripherals

## Memory-mapped I/O

- RV32I has **no I/O instructions**, only `lw` and `sw`
- **MMIO**: devices and memory share **one address space**
  - read a device register with a **load**, write it with a **store**
- A device is a **set of registers**, each with an address and a function
  (data, control, status)
- The **interconnect** decides from the address who answers

| Slave | Base | Size |
|---|---|---|
| IMEM window | `0x0000_0000` | 64 KiB |
| DMEM window | `0x1000_0000` | 64 KiB |
| UART | `0x2000_0000` | 4 KiB |
| Timer | `0x2000_1000` | 4 KiB |
| GPIO | `0x2000_2000` | 4 KiB |

- The program starts at `0x0000_0000`, the reset value of the PC
- Regions are **power-of-two** sized and **naturally aligned**
- An address outside every region is a **decode error**

## Accessing a device from software

```c
#define REG32(addr)  (*(volatile uint32_t *)(addr))
#define GPIO_BASE    0x20002000u
#define GPIO_OUT     REG32(GPIO_BASE + 0x00)

GPIO_OUT = 0xA5;          // a store to 0x2000_2000
```

```
lui  x10, 0x20002         # x10 = 0x2000_2000
addi x5,  x0, 0xA5
sw   x5,  0(x10)          # the crossbar sends it to the GPIO
```

- `volatile`: every access **must happen**, in program order

## From a store to a register

`sw t0, 0(t1)` with `t1 = 0x2000_2000`:

1. the LSU starts an OBI **write** on the data port
2. crossbar **decoder**: `0x2000_2xxx` selects `SLAVE_GPIO`
3. crossbar **arbiter**: the GPIO is free, the data master wins
4. the **GPIO** accepts the address phase, writes its register, answers
5. the crossbar routes `rvalid` back, the LSU retires the store

- Steps 2, 3 and 5: the crossbar (next chapter)
- Step 4: the slave (chapter after that)

## Comparison with FPRO

| | FPRO bus | HIPV SoC |
|---|---|---|
| Address | 22 bits, split in fields | full 32-bit core address |
| I/O space | 64 slots of 32 registers | regions of any power-of-two size |
| Access time | fixed, one cycle | as long as the slave needs (`gnt`, `rvalid`) |
| Interconnect | decoder and mux | crossbar with arbitration |

## What the platform does not have yet

- No traps, interrupts or CSRs: `ecall`, `ebreak` decode as **nops**
- `TimerOverflow` is brought out of the SoC, nothing uses it yet
- No bus error path: a decode error returns **zero**
