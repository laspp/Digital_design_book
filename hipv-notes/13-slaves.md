# Peripherals as OBI slaves: GPIO, timer, UART

## The contract with the crossbar

Every peripheral connected to the crossbar must respect a contract. It must give exactly one response for every accepted request, including writes. The LSU waits for `rvalid` on a store, and without it the core hangs. It must capture the address at the handshake, because `ObiAddr` is valid only in the address phase. Its `gnt` must not depend on `req`. Its responses must come in order, one at a time. Finally, in the subset of OBI used by HIPV there is no `rready` and no `err`.

## Four parts of a peripheral

A peripheral consists of four parts, shown in the figure below. The custom logic is what the device actually does, such as counting, sending bytes or driving pins. The register map defines the registers and their offsets, which is the view of the device that software has. The OBI slave interface, the wrapper, accepts requests and responds to them. It contains a write decoder, which produces one enable per register, and a read multiplexer. The last part is the driver, a set of C functions that load and store the registers.

![Anatomy of an OBI slave peripheral.](img/obi-slave-anatomy.pdf)

The HIPV peripherals need no state machine in their slave interface. Every access takes one cycle, so `ObiGnt` is permanently 1, and `ObiRvalid` is simply the accepted request delayed by one flip-flop. Writes take effect in the address phase, and reads are answered in the response phase. The FPro slaves of earlier years had an FSM with an address and a response state, in which `gnt` was 0. The interface is simpler without it, and back-to-back accesses become possible.

## GPIO: the base example

The GPIO has two independent groups of pins, `GpioOut`, connected to eight LEDs, and `GpioIn`, connected to eight switches. It has no custom logic, only two registers, and its base address is `0x2000_2000`.

| Offset | Name | Access | Function |
|---|---|---|---|
| `0x00` | `GPO` | RW | drives `GpioOut`, reads back |
| `0x04` | `GPI` | RO | the `GpioIn` pins, registered |

The register index is given by `ObiAddr[6:2]`, since the upper bits of the address have already been decoded by the crossbar. The module has an OBI slave port and the pins.

```systemverilog
module gpio #(parameter NUM_IN = 8, parameter NUM_OUT = 8) (
  input  logic               clk, reset,
  input  logic               ObiReq,      // OBI slave port
  output logic               ObiGnt,
  input  logic [31:0]        ObiAddr,
  input  logic               ObiWe,
  input  logic [3:0]         ObiBe,
  input  logic [31:0]        ObiWdata,
  output logic               ObiRvalid,
  output logic [31:0]        ObiRdata,
  input  logic [NUM_IN-1:0]  GpioIn,      // pins
  output logic [NUM_OUT-1:0] GpioOut);
```

The OBI slave interface is identical in every peripheral. It grants every request, delays the accepted request by one cycle to produce `ObiRvalid`, and captures the write flag and the register index for the response phase.

```systemverilog
  assign ObiGnt = 1'b1;
  assign Accept = ObiReq & ObiGnt;

  flopenr #(1) validreg(.clk(clk), .reset(reset), .en(1'b1),   .D(Accept),       .Q(ObiRvalid));
  flopenr #(1) wereg   (.clk(clk), .reset(reset), .en(Accept), .D(ObiWe),        .Q(WeQ));
  flopenr #(5) addrreg (.clk(clk), .reset(reset), .en(Accept), .D(ObiAddr[6:2]), .Q(AddrQ));
```

The write path and the read path complete the GPIO.

```systemverilog
  assign ByteMask = {{8{ObiBe[3]}}, {8{ObiBe[2]}}, {8{ObiBe[1]}}, {8{ObiBe[0]}}};
  assign WrGpo    = Accept & ObiWe & (ObiAddr[6:2] == GPO);
  flopenr #(NUM_OUT) gporeg(.clk(clk), .reset(reset), .en(WrGpo),
                            .D(ObiWdata[NUM_OUT-1:0] & ByteMask[NUM_OUT-1:0]), .Q(GpioOut));

  flopenr #(NUM_IN) gpireg(.clk(clk), .reset(reset), .en(1'b1), .D(GpioIn), .Q(GpioInQ));

  always_comb begin
    ObiRdata = '0;
    if (ObiRvalid & ~WeQ)
      case (AddrQ)
        GPO:     ObiRdata = 32'(GpioOut);
        GPI:     ObiRdata = 32'(GpioInQ);
        default: ObiRdata = '0;
      endcase
  end
```

The write decoder combines the handshake, the write flag and the register index. The input pins are registered, which keeps them stable during the response and is the first step towards a synchronizer, because the switches are asynchronous to `clk`. The read multiplexer uses the captured index `AddrQ`, and it outputs zero when there is no read response.

![The GPIO in a write and a read.](img/gpio_access.pdf)

![The complete GPIO.](img/gpio-slave.pdf){width=85%}

The driver of the GPIO consists of two one-line functions.

```c
#define GPIO_OUT    REG32(GPIO_BASE + 0x00)
#define GPIO_IN     REG32(GPIO_BASE + 0x04)
static inline void     gpio_write(uint32_t value) { GPIO_OUT = value; }
static inline uint32_t gpio_read_in(void)         { return GPIO_IN; }
```

## Timer: more registers and a counter

The timer uses the same OBI interface, line for line, and its base address is `0x2000_1000`. What is new is the custom logic, a 64-bit counter with a comparator, read-only registers that together are wider than a word, and an output, `Overflow`. Its register map is given in the table below.

| Offset | Name | Access | Function |
|---|---|---|---|
| `0x00` | `CONF` | RW | bit 0 enable, bit 1 clear |
| `0x04` | `COUNT_LO` | RO | counter bits 31:0 |
| `0x08` | `COUNT_HI` | RO | counter bits 63:32 |
| `0x0C` | `CMP_LO` | RW | compare bits 31:0 |
| `0x10` | `CMP_HI` | RW | compare bits 63:32 |

```systemverilog
  assign WrConf  = Accept & ObiWe & (ObiAddr[6:2] == CONF);
  assign WrCmpLo = Accept & ObiWe & (ObiAddr[6:2] == CMPLO);
  assign WrCmpHi = Accept & ObiWe & (ObiAddr[6:2] == CMPHI);
  ...
  counter #(64) cnt(.clk(clk), .reset(reset | Conf[1]), .en(Conf[0]), .Count(Count));
  assign Overflow = (Count >= {CmpHi, CmpLo});
```

![The timer peripheral.](img/timer-slave.pdf){width=85%}

The `COUNT` registers have no write enable, so they are read-only by construction: writes to them are accepted and answered, but ignored. The output `Overflow` is a level, not a pulse. Because the compare registers reset to 0, software must set the compare value before enabling the counter.

Reading a 64-bit counter with a 32-bit core requires care. The two halves are read with two loads in two different cycles, and the low word may wrap around in between, which would give an error of $2^{32}$. The driver therefore reads the high word twice and repeats the read of the low word if the high word changed.

```c
uint64_t timer_get(void)
{
    uint32_t hi  = TIMER_COUNT_HI;
    uint32_t lo  = TIMER_COUNT_LO;
    uint32_t hi2 = TIMER_COUNT_HI;
    if (hi != hi2) {          /* low word wrapped between the reads */
        lo = TIMER_COUNT_LO;
        hi = hi2;
    }
    return ((uint64_t)hi << 32) | lo;
}
```

An alternative solution in hardware is to latch `COUNT_HI` whenever `COUNT_LO` is read.

## UART: a peripheral that takes time

For the GPIO and the timer, a register access is the whole operation. The UART is different. Sending one byte at 19200 baud takes about 0.5 ms, which is some 26 000 cycles at 50 MHz. This raises two questions: what happens if software writes faster than the line can send, and what happens if a byte arrives and nobody reads it? The answer is buffers and a status register. The base address of the UART is `0x2000_0000`.

![One 8N1 frame, the byte `0x41`.](img/uart_frame.pdf)

The line idles high. The frame format is 8N1: a start bit 0, eight data bits with the least significant bit first, and a stop bit 1. The register `SPEED` holds f_clk / baud, rounded to a multiple of 16, because the receiver oversamples each bit 16 times. At 50 MHz and 19200 baud this gives 2592.

![Inside `uarttx`: baud generator, shift register and control FSM.](img/uarttx.pdf){width=85%}

The transmitter and the receiver come from the lab and are reused unchanged. The receiver waits for the falling edge of the start bit, then counts 8 ticks to reach the middle of the start bit, and then 16 ticks to reach the middle of each data bit. Sampling in the middle of each bit gives the most tolerance to a mismatch between the clocks of the transmitter and the receiver. The register map of the UART is given in the table below.

| Offset | Name | Access | Function |
|---|---|---|---|
| `0x00` | `CONF` | RW | reserved |
| `0x04` | `SPEED` | RW | clock cycles per bit |
| `0x08` | `TX` | RW | write: send byte 7:0 |
| `0x0C` | `RX` | RO | received byte, **pops** the buffer |
| `0x10` | `STATUS` | RO | bit 1 RX available, bit 0 TX empty |

![The UART peripheral.](img/uart-slave.pdf)

The two buffers of the UART are one-word buffers with a full flag, taken from the FPro UART.

```systemverilog
  interface_circuit #(.DATA_WIDTH(32)) txbuf(          // filled by the bus
    .clock(clk), .reset(reset), .r_input(ObiWdata),
    .write_req(WrTx), .read_req(TxDone), .rx_empty(TxEmpty), .r_out(TxData));

  interface_circuit #(.DATA_WIDTH(32)) rxbuf(          // filled by the line
    .clock(clk), .reset(reset), .r_input({24'b0, RxByte}),
    .write_req(RxDone), .read_req(RdRx), .rx_empty(RxEmpty), .r_out(RxData));

  assign Status = {30'b0, ~RxEmpty, TxEmpty};
```

![The buffers sit on the boundary between the fast bus side and the slow serial side.](img/uart-buffers.pdf){width=85%}

In the TX buffer the producer is the bus and the consumer is the transmitter, while in the RX buffer the producer is the receiver and the consumer is the bus. Thanks to the buffers, the bus never waits for the line. Every access takes one cycle, and software polls the `STATUS` register to know when it can write or read.

![The TX buffer at work.](img/uart_tx_buffer.pdf)

![The RX buffer at work.](img/uart_rx_buffer.pdf)

Two details of the UART are subtle.

```systemverilog
  assign RdRx = ObiRvalid & ~WeQ & (AddrQ == RXREG);   // pop in the response phase
  flopenr #(1) txstartreg(.clk(clk), .reset(reset), .en(1'b1), .D(WrTx), .Q(TxStartQ));
```

The first is that the RX buffer is popped in the response phase. If it were popped in the address phase, a byte arriving in that same cycle would replace the byte being read, and would then be read a second time. The general rule is that a side effect of a read belongs with the data, not with the request.

The second is that the transmitter is started one cycle late. The buffer and the transmitter both load at the same clock edge, so with `tx_start = WrTx` the transmitter sent the old value of the buffer. This bug was found by the unit testbench, and it illustrates a general rule: two registers that load on the same edge cannot pass data to each other.

![Why `tx_start` is delayed.](img/uart_txstart.pdf)

The driver functions wait for the corresponding status bit and then access the data register.

```c
void uart_putc(char c)
{
    while (!(UART_STATUS & UART_STATUS_TX_EMPTY))
        ;
    UART_TX = (uint8_t)c;
}

char uart_getc(void)
{
    while (!(UART_STATUS & UART_STATUS_RX_AVAIL))
        ;
    return (char)(UART_RX & 0xFFu);
}
```

The FPro UART solved the same problem differently. It kept `gnt` at 0 while its buffer was full, so a store stalled the core, and with it every master waiting for that slave. The HIPV UART always grants and leaves the waiting to software. Both approaches are legal OBI.

## Adding a new slave

Adding a new slave to the SoC takes five steps, listed in the table below.

| Step | File | Change |
|---|---|---|
| 1 | `config/hipv_soc_pkg.sv` | index, `NUM_SLAVES`, base and size |
| 2 | `rtl/interconnect/obi_decoder.sv` | one `SlaveSel` line |
| 3 | `rtl/periph/<name>.sv` | the slave, from the GPIO pattern |
| 4 | `rtl/top/hipv_soc.sv` | the instance, at its slot |
| 5 | `sw/bsp/hipv.h` | register map for software |

The crossbar `obi_xbar` needs no change, since it grows with `NUM_SLAVES`. The most common mistakes made when adding a slave, and the symptoms they cause, are collected in the table below.

| Symptom | Cause |
|---|---|
| first store to the slave hangs the core | no `ObiRvalid` for writes |
| reads return the wrong register | read mux uses live `ObiAddr`, not `AddrQ` |
| slave unreachable, reads give zero | `SlaveSel` line missing |
| a read value appears twice | read side effect in the address phase |
