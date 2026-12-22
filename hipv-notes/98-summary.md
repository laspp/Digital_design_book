# Summary {-}

In these notes we have built a complete system on chip, from a single line of SystemVerilog to a program running on an FPGA. Along the way, a few ideas appeared again and again.

The first is the handshake. Inside the core, the valid/ready handshake lets each stage of the pipeline proceed at its own pace, so that a slow memory access stalls only the stages that depend on it. Outside the core, the request/grant handshake of OBI plays the same role on the bus. In both cases, data moves only when the sender offers it and the receiver accepts it, and this single rule removes a whole class of timing assumptions from the design.

The second is the separation between what a block does and how it is connected. The stages of the core, the crossbar and the peripherals all expose small, well-defined interfaces. Every peripheral uses the same OBI slave wrapper, line for line, and the crossbar grows with the number of slaves without any change to its code. This is what makes it possible to add a new peripheral in five small steps.

The third is that timing decides the hardware. Whether a memory reads synchronously or asynchronously determines whether it becomes block RAM, distributed RAM or flip-flops. Whether a side effect happens in the address phase or in the response phase determines whether a byte is read once or twice. Two registers that load at the same clock edge cannot pass data to each other. Most of the subtle bugs described in these notes come from getting one of these cycle-level details wrong, which is why every block is first tested on its own in simulation.

The HIPV SoC is deliberately simple. It has no interrupts, no control and status registers and no memory protection, and its byte stores take an extra cycle. These simplifications keep the design small enough to be read in full, and each of them is a natural starting point for extending the system.
