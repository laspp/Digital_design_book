# Peripherals as OBI slaves: GPIO, timer, UART

## The contract with the crossbar

- **One response per accepted request**, also for writes
  - the LSU waits for `rvalid` on a store, without it the core hangs
- **Capture the address** at the handshake: `ObiAddr` is valid only in the
  address phase
- **`gnt` does not depend on `req`**
- Responses **in order**, one at a time
- Our subset: no `rready`, no `err`

## Four parts of a peripheral

![Anatomy of an OBI slave peripheral.](img/obi-slave-anatomy.pdf)

1. **Custom logic**: what the device does (counter, UART, pins)
2. **Register map**: registers and their offsets, the software view
3. **OBI slave interface** (the *wrapper*): accept and respond, a **write
   decoder** (one enable per register) and a **read mux**
4. **Driver**: C functions that load and store the registers

- No state machine in the HIPV peripherals:
  - every access takes **one cycle**, `ObiGnt = 1`
  - `ObiRvalid` = accepted request delayed by one flip-flop
  - **write** in the address phase, **read** in the response phase
- (The FPRO slaves of earlier years had an ADDR/RESP FSM with `gnt = 0` in
  RESP. Simpler without, and back-to-back accesses are possible.)

## GPIO: the base example

- Two independent groups of pins: `GpioOut` (8 LEDs), `GpioIn` (8 switches)
- No custom logic, just two registers. Base `0x2000_2000`.

| Offset | Name | Access | Function |
|---|---|---|---|
| `0x00` | `GPO` | RW | drives `GpioOut`, reads back |
| `0x04` | `GPI` | RO | the `GpioIn` pins, registered |

- Register index = `ObiAddr[6:2]`, upper bits already decoded by the crossbar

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

**OBI slave interface** (identical in every peripheral)

```systemverilog
  assign ObiGnt = 1'b1;
  assign Accept = ObiReq & ObiGnt;

  flopenr #(1) validreg(.clk(clk), .reset(reset), .en(1'b1),   .D(Accept),       .Q(ObiRvalid));
  flopenr #(1) wereg   (.clk(clk), .reset(reset), .en(Accept), .D(ObiWe),        .Q(WeQ));
  flopenr #(5) addrreg (.clk(clk), .reset(reset), .en(Accept), .D(ObiAddr[6:2]), .Q(AddrQ));
```

**Write path and read path**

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

- Write decoder: handshake **and** write **and** index
- Input pins are registered: stable during the response, and the first step
  towards a synchronizer (the switches are asynchronous to `clk`)
- Read mux uses the **captured** `AddrQ`, zero when there is no read response

![The GPIO in a write and a read.](img/gpio_access.pdf)

![The complete GPIO.](img/gpio-slave.pdf){width=85%}

```c
#define GPIO_OUT    REG32(GPIO_BASE + 0x00)
#define GPIO_IN     REG32(GPIO_BASE + 0x04)
static inline void     gpio_write(uint32_t value) { GPIO_OUT = value; }
static inline uint32_t gpio_read_in(void)         { return GPIO_IN; }
```

## Timer: more registers and a counter

- Same OBI interface, line for line. Base `0x2000_1000`.
- New: custom logic (64-bit counter, comparator), read-only registers wider
  than a word, an output `Overflow`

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

- No write enable for `COUNT_*`: read-only by construction, writes are
  accepted and answered, but ignored
- `Overflow` is a **level**: compare registers reset to 0, so set the compare
  **before** enabling

**Reading a 64-bit counter with a 32-bit core**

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

- Two loads, two different cycles: the low word may wrap in between, an
  error of $2^{32}$
- Alternative in hardware: latch `COUNT_HI` when `COUNT_LO` is read

## UART: a peripheral that takes time

- GPIO and timer: a register access **is** the operation
- UART: one byte at 19200 baud takes about 0.5 ms, **26 000** cycles at 50 MHz
- What if software writes faster than the line? What if a byte arrives and
  nobody reads it? Answer: **buffers** and a **status register**
- Base `0x2000_0000`

![One 8N1 frame, the byte `0x41`.](img/uart_frame.pdf)

- Line idles high. **8N1**: start bit 0, 8 data bits LSB first, stop bit 1
- `SPEED = f_clk / baud`, rounded to a multiple of 16 (receiver oversamples
  16 times): 50 MHz, 19200 baud gives 2592

![Inside `uarttx`: baud generator, shift register and control FSM.](img/uarttx.pdf){width=85%}

- Transmitter and receiver come from the lab, reused unchanged
- Receiver: waits for the falling edge, then 8 ticks to the middle of the
  start bit, then every 16 ticks to the middle of each data bit. Sampling
  in the middle gives the most tolerance to clock mismatch.

| Offset | Name | Access | Function |
|---|---|---|---|
| `0x00` | `CONF` | RW | reserved |
| `0x04` | `SPEED` | RW | clock cycles per bit |
| `0x08` | `TX` | RW | write: send byte 7:0 |
| `0x0C` | `RX` | RO | received byte, **pops** the buffer |
| `0x10` | `STATUS` | RO | bit 1 RX available, bit 0 TX empty |

![The UART peripheral.](img/uart-slave.pdf)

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

- One-word buffer + full flag, taken from the FPRO UART
- TX: producer = bus, consumer = transmitter. RX: producer = receiver,
  consumer = bus
- The bus never waits for the line: one-cycle accesses, software polls `STATUS`

![The TX buffer at work.](img/uart_tx_buffer.pdf)

![The RX buffer at work.](img/uart_rx_buffer.pdf)

**Two subtle points**

```systemverilog
  assign RdRx = ObiRvalid & ~WeQ & (AddrQ == RXREG);   // pop in the response phase
  flopenr #(1) txstartreg(.clk(clk), .reset(reset), .en(1'b1), .D(WrTx), .Q(TxStartQ));
```

- **Pop in the response phase**: a byte arriving in the address-phase cycle
  would otherwise replace the byte being read, and be read twice.
  Rule: a read side effect goes with the **data**, not with the request.
- **Start the transmitter one cycle late**: buffer and transmitter both load
  at the same edge, so with `tx_start = WrTx` the transmitter sent the
  **old** buffer value. Found by the unit testbench. Two registers on the
  same edge cannot pass data to each other.

![Why `tx_start` is delayed.](img/uart_txstart.pdf)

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

- FPRO UART: `gnt = 0` while full, a store **stalls the core** (and every
  master waiting for that slave). HIPV UART: always `gnt = 1`, software
  polls. Both are legal OBI.

## Adding a new slave

| Step | File | Change |
|---|---|---|
| 1 | `config/hipv_soc_pkg.sv` | index, `NUM_SLAVES`, base and size |
| 2 | `rtl/interconnect/obi_decoder.sv` | one `SlaveSel` line |
| 3 | `rtl/periph/<name>.sv` | the slave, from the GPIO pattern |
| 4 | `rtl/top/hipv_soc.sv` | the instance, at its slot |
| 5 | `sw/bsp/hipv.h` | register map for software |

- `obi_xbar` needs **no change**, it grows with `NUM_SLAVES`

| Symptom | Cause |
|---|---|
| first store to the slave hangs the core | no `ObiRvalid` for writes |
| reads return the wrong register | read mux uses live `ObiAddr`, not `AddrQ` |
| slave unreachable, reads give zero | `SlaveSel` line missing |
| a read value appears twice | read side effect in the address phase |
