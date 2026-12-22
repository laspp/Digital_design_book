# OBI crossbar

## Why a crossbar?

On a shared bus only one transaction can take place at a time, regardless of how many masters there are. A crossbar instead provides a path from every master to every slave. Accesses to different slaves run in parallel, and only accesses to the same slave are serialized. In our system this matters, because the core often fetches an instruction from RAM and stores to the GPIO in the same cycles.

![The crossbar as a matrix. Left: different slaves, both masters connected. Right: both want the DMEM, the arbiter connects only one.](img/xbar-matrix.pdf)

As the figure shows, a crossbar can be drawn as a matrix in which masters are rows and slaves are columns. A crosspoint connects one master with one slave, and at most one crosspoint can be active in each row and in each column.

## Structure of `obi_xbar`

The internal structure of the crossbar is shown in the figure below.

![Inside `obi_xbar`: a decoder per master, an arbiter and request multiplexer per slave, pending slave registers for the responses.](img/xbar.pdf)

In the address phase, each master has a decoder, which turns the address into a one-hot slave select. Each slave has an arbiter, which picks one of the requesting masters, and a request multiplexer, which passes the signals of the winner on to the slave. In the response phase, each master has a pending slave register, which remembers which slave owes it an answer. An access to an unmapped address is answered by an internal error responder. The sizes of the crossbar come from the package `hipv_soc_pkg`, which defines `NUM_MASTERS = 2`, `NUM_SLAVES = 5`, `MASTER_D = 0` and `MASTER_I = 1`.

## Address decoding

The decoder compares only the top bits of the address with the base address of each region, since the low bits are the offset within the region. For the 64 KiB memory windows it compares bits 31 to 16, and for the 4 KiB peripheral regions bits 31 to 12.

```systemverilog
  localparam int unsigned MEM_LSB    = 16;  // 64 KiB: compare Addr[31:16]
  localparam int unsigned PERIPH_LSB = 12;  // 4 KiB:  compare Addr[31:12]

  always_comb begin
    SlaveSel = '0;
    SlaveSel[SLAVE_IMEM] = (Addr[31:MEM_LSB]    == IMEM_BASE[31:MEM_LSB]);
    ...
    SlaveSel[SLAVE_GPIO] = (Addr[31:PERIPH_LSB] == GPIO_BASE[31:PERIPH_LSB]);
  end

  assign DecErr = ~|SlaveSel;
```

For example, the address `0x2000_2008` has `Addr[31:12] = 0x20002`, so it belongs to the GPIO. If no region matches, `DecErr` is set. There is one decoder per master, created with a `generate for` loop.

```systemverilog
  generate
    for (m = 0; m < NUM_MASTERS; m++) begin : gen_decode
      obi_decoder dec(.Addr(MAddr[m*32 +: 32]), .SlaveSel(SlaveSel[m]),
                      .DecErr(DecErr[m]));
    end
  endgenerate
```

![The decoders after elaboration, one copy per master.](img/xbar-gen-decode.pdf){width=70%}

We use `generate` because, written by hand, the number of masters would be fixed in the code. With the loop, adding a third master gives it a decoder automatically.

## Arbitration

Two masters may want the same slave in the same cycle, but a slave can grant at most one request per cycle. Choosing which request is granted is the task of arbitration. Common schemes include fixed priority, round robin, weighted round robin and time division, and the choice between them is a trade-off between fairness and hardware cost. The figure below compares several schemes on the same sequence of requests.

![Arbitration schemes on the same requests.](img/arb-schemes.pdf){width=85%}

HIPV uses a fixed-priority arbiter, in which the master with the lowest index wins. Since `MASTER_D = 0`, data accesses beat instruction fetches.

```systemverilog
module obi_arbiter #(parameter NUM_MASTERS = 2) (
  input  logic [NUM_MASTERS-1:0] Req,
  output logic [NUM_MASTERS-1:0] Grant);

  always_comb begin
    Grant = '0;
    for (int i = NUM_MASTERS - 1; i >= 0; i--)
      if (Req[i]) begin
        Grant    = '0;
        Grant[i] = 1'b1;
      end
  end
endmodule
```

The loop runs downwards, so the lowest index is visited last and overwrites any earlier choice. The arbiter has no clock and no state, and it is synthesized as a priority encoder.

![The arbiter as a priority encoder, for three masters.](img/arbiter.pdf){width=70%}

Fixed priority can starve the masters with lower priority. In our system this is not a problem, because the LSU issues at most one transaction per instruction, so the IFU always gets its turn. The figure below compares fixed priority with round robin.

![Fixed priority versus round robin.](img/arb_policies.pdf)

## Per slave: arbiter, busy flag, request multiplexer

For each slave, a `generate` loop creates the logic shown in the figure below: the collection of requests, the arbiter, a busy flag and the request multiplexer.

![One copy of the per-slave loop, `gen_slave[s]`, for the DMEM.](img/xbar-gen-slave.pdf)

```systemverilog
  generate
    for (s = 0; s < NUM_SLAVES; s++) begin : gen_slave
      always_comb begin                  // who asks for this slave
        SlaveReqM[s] = '0;
        for (int i = 0; i < NUM_MASTERS; i++)
          SlaveReqM[s][i] = MReq[i] & SlaveSel[i][s] & ~DecErr[i];
      end

      obi_arbiter #(.NUM_MASTERS(NUM_MASTERS)) arb(.Req(SlaveReqM[s]), .Grant(GrantM[s]));

      // a busy slave owes a response and must not get a new access
      assign SReq[s] = |SlaveReqM[s] & ~SlaveBusy[s];
      always_ff @(posedge clk)
        if (reset) SlaveBusy[s] <= 1'b0;
        else if (SReq[s] & SGnt[s]) SlaveBusy[s] <= 1'b1;
        else if (SRvalid[s]) SlaveBusy[s] <= 1'b0;

      always_comb begin                  // request mux
        SAddr[s*32 +: 32] = '0;  SWe[s] = 1'b0;  ...
        for (int i = 0; i < NUM_MASTERS; i++)
          if (GrantM[s][i]) begin
            SAddr[s*32 +: 32]  = MAddr[i*32 +: 32];
            SWe[s]             = MWe[i];
            SBe[s*4 +: 4]      = MBe[i*4 +: 4];
            SWdata[s*32 +: 32] = MWdata[i*32 +: 32];
          end
      end
    end
  endgenerate
```

The code contains two kinds of loops. The outer loop, over the `genvar s`, copies hardware once per slave, while the inner loops, over the `int i`, build the bits of one vector. The flag `SlaveBusy` allows only one transaction per slave at a time, which keeps the responses in order. Because `GrantM[s]` is one-hot, the loop in the request multiplexer describes a multiplexer. Its outputs default to zero, which prevents both latches and stale addresses.

![`SlaveSel` and `SlaveReqM` hold the same bits seen from two sides.](img/xbar-arrays.pdf){width=85%}

The arrays used in the crossbar are easiest to understand side by side, as in the figure above and the table below. `SlaveSel` is indexed by master and tells where a master wants to go, while `SlaveReqM` holds the same bits indexed by slave and tells who asks for a slave.

| Signal | One per | Meaning |
|---|---|---|
| `SlaveSel[m]` | master | **where** master `m` wants to go |
| `SlaveReqM[s]` | slave | **who** asks slave `s` |
| `GrantM[s]` | slave | **who wins** slave `s` |

## Grant back to the master

The grant returned to a master must reflect what really happened at the slave.

```systemverilog
  always_comb begin
    NormalGnt = '0;
    for (int i = 0; i < NUM_MASTERS; i++)
      for (int j = 0; j < NUM_SLAVES; j++)
        if (GrantM[j][i] & SReq[j] & SGnt[j]) NormalGnt[i] = 1'b1;
  end
  assign MGnt = NormalGnt | ErrGnt;
```

Master `i` receives `gnt` only if the arbiter chose it, the request went out because the slave was not busy, and the slave accepted it. A decision of the arbiter is therefore not yet a grant, and a winner may still have to wait.

## Routing the responses

OBI responses carry no identifier: `rvalid` and `rdata` simply arrive. By the time they do, the master may already show a new address, so the address cannot be used to route the response. The crossbar must therefore remember, at the moment of the grant, which slave owes an answer to which master.

![One copy of the response loop, `gen_response[m]`, for the data master.](img/xbar-gen-response.pdf)

```systemverilog
  generate
    for (m = 0; m < NUM_MASTERS; m++) begin : gen_response
      always_ff @(posedge clk)
        if (reset) begin
          PendValid[m] <= 1'b0;  PendSlave[m] <= '0;
        end else if (NormalGnt[m]) begin
          PendValid[m] <= 1'b1;
          for (int j = 0; j < NUM_SLAVES; j++)
            if (GrantM[j][m] & SReq[j] & SGnt[j]) PendSlave[m] <= SEL_W'(j);
        end else if (MRvalid[m]) PendValid[m] <= 1'b0;

      assign MRvalid[m] = (PendValid[m] & SRvalid[PendSlave[m]]) | ErrPend[m];
      assign MRdata[m*32 +: 32] = ErrPend[m] ? 32'b0 : SRdata[PendSlave[m]*32 +: 32];
    end
  endgenerate
```

![ASM chart of the pending slave register: `PendValid[m]` is the state.](img/xbar-pend-slave-asm.pdf){width=65%}

The register `PendSlave[m]` holds the binary index of the slave, which for five slaves needs `$clog2(5) = 3` bits. The response path is thus the read multiplexer of a bus, but selected by a register instead of by the address. This works because each master has only one outstanding transaction. A master with several outstanding transactions, such as a prefetcher, would need a FIFO of pending slaves per master.

## Contention and unmapped addresses

The figure below shows both masters reading the DMEM window in the same cycle. In cycle 1 both request, and D is granted. In cycle 2 the DMEM answers D, while I is blocked by `SlaveBusy`. In cycle 3 I is granted, and in cycle 4 the DMEM answers I. Accesses to the same slave thus take four cycles in total, while accesses to different slaves would both be done after two cycles.

![Both masters read the DMEM window in the same cycle.](img/xbar_contention.pdf)

An access to an unmapped address sets `DecErr`. The error responder then grants the request at once and answers one cycle later with zero data, so the bus never hangs on a stray pointer.
