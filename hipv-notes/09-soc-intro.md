# SoC development and on-chip communication

## What is a SoC?

- **System on chip**: one integrated circuit with the basic parts of a computer
  - a CPU
  - simple I/O peripherals
  - special-purpose hardware accelerators
- On an FPGA we **choose** each part:
  - tailor the processor (a *soft* processor)
  - include only the peripherals we need
  - build accelerators for heavy computation
- HIPV is the CPU of our SoC

## Hardware or software?

- Every function can go into **software** (flexible, slower) or
  **hardware** (fast, fixed)
- **HW/SW partition**: deciding which is which
- **HW/SW co-design**: both developed **concurrently**
- **IP cores**: pre-designed blocks (UART, SPI, I2C, Ethernet), from the
  vendor, a third party, or ourselves

## Development flow

![Development flow of an FPGA SoC. The hardware path hands the memory map to the software path.](img/soc-flow.pdf){width=85%}

1. **Partition**
2. **Hardware path**: select IP cores, design custom cores with a bus
   wrapper, assemble the platform and the **address map**, simulate,
   synthesize, place and route, giving the **bitstream**
3. **Software path**: drivers and BSP (need the **memory map**),
   application in C, giving the **memory image**
4. **Integrate** on the board
5. System-level **test**, and back if it fails

## On-chip interconnect

- Connects the processor, IP blocks and on-chip memory
- Wires scale **worse** than transistors:
  - the interconnect limits performance
  - up to half of system power
  - a large part of the design effort
- What we ask of it:
  - **bandwidth**: data per unit of time
  - **latency**: time from request to response
  - **master/slave**: the master initiates, the slave responds
  - **concurrency**: several masters at once?
  - **clock domains**
- **Topology** (shared bus, crossbar, ring, mesh), **protocol** (rules),
  **mapping** (who is attached where)

![A basic SoC: masters, interconnect with address decoder and read data multiplexer, slaves, and a bridge.](img/soc-components.pdf){width=85%}

- **Bus**: signals shared by several blocks: clock, reset, address, data,
  control
- **Decoder**: the address selects **one** slave
- **Read multiplexer**: returns the data of the selected slave
- **Bridge**: connects two different buses (protocol, width, clock)

## Interface and protocol

- **Interface**: the set of signals
- **Protocol**: the rules of using them
- Most common rule: the **handshake**, `valid` from the sender, `ready`
  from the receiver, transfer when both are 1
- Each side works **at its own pace**: the same idea that connects the
  stages of the HIPV core

![The valid/ready handshake on a bus.](img/soc_handshake.pdf)
