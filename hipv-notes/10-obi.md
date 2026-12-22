# OBI protocol

## Why OBI?

The HIPV SoC uses the Open Bus Interface (OBI), an open specification for on-chip communication published by the OpenHW Group. OBI is simpler than AXI or Wishbone, but it is not a toy. It is synchronous, so everything is timed by the clock, and it is pipelined, so several transactions can be in flight at once. Another reason for the choice is practical: the HIPV core already speaks OBI on both of its ports.

## Blocking and pipelined transactions

Every transaction has two phases, a request and a response. In a blocking protocol, the next request waits for the response to the previous one. This is simple, but it allows only one transaction per round trip. In a pipelined protocol, requests and responses travel on separate channels, which allows up to one transaction per cycle. Pipelining does not change the latency of a single transaction, only the throughput.

General pipelining needs a transaction identifier and a reorder buffer, because responses may come back in a different order than the requests. OBI returns responses in order, so it needs neither.

![Three transactions with a round trip of three cycles, blocking versus pipelined.](img/obi_blocking_pipelined.pdf)

## Channels and signals

OBI has two channels, shown in the figure below. The manager, OBI's name for the master, sends requests on the address channel A, and the subordinate, OBI's name for the slave, sends responses on the response channel R.

![The two channels of OBI.](img/obi-channels.pdf){width=70%}

The signals of the address channel are listed in the first table, and those of the response channel in the second.

| Signal | Meaning |
|---|---|
| `req` | request valid, from the manager |
| `gnt` | grant, request accepted, from the subordinate |
| `addr` | address |
| `we` | 1 = write, 0 = read |
| `be` | byte enables, which bytes of `wdata` are valid |
| `wdata` | write data |

| Signal | Meaning |
|---|---|
| `rvalid` | response valid |
| `rready` | manager can accept the response |
| `rdata` | read data |
| `err` | the transaction failed |

The byte enables select the bytes of the word that take part in a transaction, as the following table shows for a few examples.

| `be` | Byte 3 | Byte 2 | Byte 1 | Byte 0 |
|---|---|---|---|---|
| `0001` | | | | x |
| `0100` | | x | | |
| `0011` | | | x | x |
| `1111` | x | x | x | x |

## Write and read transactions

A transaction starts with the address phase, in which the manager drives the address and write signals and raises `req`. The phase ends with `gnt`, after which the manager may issue the next request. In the response phase the subordinate raises `rvalid`. For a write, this means that the write is complete. For a read, it means that `rdata` is valid, but only in that cycle.

![An OBI write. The subordinate grants after one wait cycle and completes the write with `rvalid`.](img/obi_write.pdf)

![An OBI read.](img/obi_read.pdf)

Note that a write also gets a response. Forgetting this is the most common bug in a new slave, and its effect is that the core waits forever.

## Two handshakes, outstanding transactions

Each channel has its own handshake: channel A uses `req` and `gnt`, and channel R uses `rvalid` and `rready`. Having two handshakes is what allows pipelining, because new address phases can overlap old responses. A transaction that has been accepted on channel A but not yet answered on channel R is called outstanding, and the number of outstanding transactions can be tracked with a counter.

```systemverilog
  Outstanding <= Outstanding + (req & gnt) - (rvalid & rready);
```

![A pipelined manager with up to three outstanding transactions.](img/obi_outstanding.pdf)

## OBI in HIPV

HIPV uses only the subset of OBI that the system needs. The IFU port only reads, so it has no `we`, `be` or `wdata`. The LSU port has the full set of request signals. Neither port has `rready` or `err`, which is equivalent to `rready = 1` and a subordinate that never reports an error. Each HIPV master has at most one outstanding transaction. The names of the OBI signals carry the stage that drives them, as in `ObiReqF` or `ObiGntM`.
