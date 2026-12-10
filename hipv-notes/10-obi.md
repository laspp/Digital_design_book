# OBI protocol

## Why OBI?

- **OBI**: Open Bus Interface, an open specification for on-chip
  communication (OpenHW Group)
- Simpler than AXI or Wishbone, but not a toy
- **Synchronous**: everything timed by the clock
- **Pipelined**: several transactions can be in flight
- The HIPV core already speaks OBI on both of its ports

## Blocking and pipelined transactions

- Every transaction has two phases: **request** and **response**
- **Blocking**: the next request waits for the previous response
  - simple, one transaction per round trip
- **Pipelined**: requests and responses travel on **separate channels**
  - up to one transaction per cycle
  - the latency of one transaction does **not** change, only throughput
- General pipelining needs a transaction **ID** and a **reorder buffer**
- OBI returns responses **in order**, so it needs neither

![Three transactions with a round trip of three cycles, blocking versus pipelined.](img/obi_blocking_pipelined.pdf)

## Channels and signals

![The two channels of OBI.](img/obi-channels.pdf){width=70%}

**Address channel A** (manager to subordinate)

| Signal | Meaning |
|---|---|
| `req` | request valid, from the manager |
| `gnt` | grant, request accepted, from the subordinate |
| `addr` | address |
| `we` | 1 = write, 0 = read |
| `be` | byte enables, which bytes of `wdata` are valid |
| `wdata` | write data |

**Response channel R** (subordinate to manager)

| Signal | Meaning |
|---|---|
| `rvalid` | response valid |
| `rready` | manager can accept the response |
| `rdata` | read data |
| `err` | the transaction failed |

| `be` | Byte 3 | Byte 2 | Byte 1 | Byte 0 |
|---|---|---|---|---|
| `0001` | | | | x |
| `0100` | | x | | |
| `0011` | | | x | x |
| `1111` | x | x | x | x |

## Write and read transactions

![An OBI write. The subordinate grants after one wait cycle and completes the write with `rvalid`.](img/obi_write.pdf)

1. **Address phase**: the manager drives address and write signals and
   raises `req`
2. The phase ends with `gnt`: the manager may issue the **next** request
3. **Response phase**: the subordinate raises `rvalid`
   - write: the write is **complete**
   - read: `rdata` is valid **in that cycle only**

![An OBI read.](img/obi_read.pdf)

- A write **also** gets a response. Forgetting this is the most common bug
  in a new slave: the core waits for ever.

## Two handshakes, outstanding transactions

- Channel A: `req` and `gnt`. Channel R: `rvalid` and `rready`
- Two handshakes are what allows pipelining: new address phases overlap
  old responses
- **Outstanding**: accepted on A, not yet answered on R

```systemverilog
  Outstanding <= Outstanding + (req & gnt) - (rvalid & rready);
```

![A pipelined manager with up to three outstanding transactions.](img/obi_outstanding.pdf)

## OBI in HIPV

- The **subset** the system needs:
  - IFU port: read only, no `we`, `be`, `wdata`
  - LSU port: full request signals
  - no `rready` and no `err`: as if `rready = 1` and never an error
- Each HIPV master has **at most one** outstanding transaction
- Signal names carry the stage: `ObiReqF`, `ObiGntM`, ...
