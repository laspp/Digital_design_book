# SoC development and on-chip communication

With the core complete, we turn to the system around it. In this chapter we explain what a system on chip is, how one is developed and how its components communicate. These concepts prepare the ground for the OBI protocol and for the HIPV SoC platform in the following chapters.

## What is a SoC?

A system on chip (SoC) is a single integrated circuit that contains the basic parts of a computer: a CPU, simple I/O peripherals and special-purpose hardware accelerators. On an FPGA we choose each of these parts ourselves. We can tailor the processor, since it is a soft processor built from FPGA resources, we can include only the peripherals we need, and we can build accelerators for heavy computation. In our SoC, the CPU is the HIPV core.

## Hardware or software?

Every function of a system can be implemented either in software, where it is flexible but slower, or in hardware, where it is fast but fixed. Deciding which function goes where is called hardware/software partitioning, and developing both sides concurrently is called hardware/software co-design. Systems are rarely built from scratch. Much of the hardware comes in the form of IP cores, predesigned blocks such as UART, SPI, I2C or Ethernet controllers, which are provided by the FPGA vendor, by a third party or by ourselves.

## Development flow

The development of an FPGA SoC follows the flow shown in the figure below. It starts with the partitioning of the system. The hardware path then selects the IP cores, designs custom cores with a bus wrapper, assembles the platform together with its address map, and simulates, synthesizes, places and routes the design, which yields the bitstream. The software path writes the drivers and the board support package (BSP), which need the memory map produced by the hardware path, and the application in C, which yields the memory image. The two paths meet when the system is integrated on the board. Finally, the system is tested as a whole, and if a test fails, we return to the step where the error originated.

![Development flow of an FPGA SoC. The hardware path hands the memory map to the software path.](img/soc-flow.pdf){width=85%}

## On-chip interconnect

The on-chip interconnect connects the processor, the IP blocks and the on-chip memory. Wires scale worse than transistors, so the interconnect increasingly limits the performance of a system, it can consume up to half of the system power, and it takes a large part of the design effort.

Several requirements shape an interconnect. Bandwidth is the amount of data transferred per unit of time, and latency is the time from a request to its response. Communication follows the master and slave model, in which the master initiates a transaction and the slave responds. An interconnect may need to support concurrency, with several masters active at once, and several clock domains. The design of an interconnect is described by its topology, such as a shared bus, a crossbar, a ring or a mesh, by its protocol, the rules of communication, and by its mapping, which determines which component is attached where.

![A basic SoC: masters, interconnect with address decoder and read data multiplexer, slaves, and a bridge.](img/soc-components.pdf){width=85%}

The figure above shows the components of a basic SoC. A bus is a set of signals shared by several blocks: clock, reset, address, data and control signals. The decoder uses the address to select one slave, and the read multiplexer returns the data of the selected slave to the master. A bridge connects two different buses, converting between their protocols, data widths or clocks.

## Interface and protocol

Communication between blocks is described by two things. The interface is the set of signals, and the protocol is the set of rules for using them. The most common rule is the handshake. The sender drives `valid`, the receiver drives `ready`, and a transfer takes place when both are 1. In this way each side works at its own pace, which is the same idea that connects the stages of the HIPV core.

![The valid/ready handshake on a bus.](img/soc_handshake.pdf)
