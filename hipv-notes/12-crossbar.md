# OBI crossbar

## Why a crossbar?

- **Shared bus**: one transaction at a time, for all masters
- **Crossbar**: a path from every master to every slave
  - accesses to **different** slaves run **in parallel**
  - only accesses to the **same** slave are serialized
- Our case: fetch from RAM and store to GPIO in the **same cycles**

![The crossbar as a matrix. Left: different slaves, both masters connected. Right: both want the DMEM, the arbiter connects only one.](img/xbar-matrix.pdf)

- Masters are rows, slaves are columns, a **crosspoint** connects one pair
- At most **one** active crosspoint per row and per column

## Structure of `obi_xbar`

![Inside `obi_xbar`: a decoder per master, an arbiter and request multiplexer per slave, pending slave registers for the responses.](img/xbar.pdf)

- **Address phase**
  - one **decoder** per master: address to one-hot slave select
  - one **arbiter** per slave: picks one requesting master
  - one **request mux** per slave: passes the winner's signals
- **Response phase**
  - one **pending slave register** per master: who owes me an answer?
- Unmapped address: internal **error responder**
- Sizes come from the package `hipv_soc_pkg`: `NUM_MASTERS = 2`,
  `NUM_SLAVES = 5`, `MASTER_D = 0`, `MASTER_I = 1`

## Address decoding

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

- Compare only the **top bits**, the low bits are the offset in the region
- Example: `0x2000_2008` has `Addr[31:12] = 0x20002`, so it is the GPIO
- One decoder **per master**, made with `generate for`:

```systemverilog
  generate
    for (m = 0; m < NUM_MASTERS; m++) begin : gen_decode
      obi_decoder dec(.Addr(MAddr[m*32 +: 32]), .SlaveSel(SlaveSel[m]),
                      .DecErr(DecErr[m]));
    end
  endgenerate
```

![The decoders after elaboration, one copy per master.](img/xbar-gen-decode.pdf){width=70%}

- Why `generate`: written by hand the number of masters would be fixed in
  the code. With the loop, a third master gets its decoder automatically.

## Arbitration

- Two masters may want the **same slave** in the same cycle
- At most **one grant** per slave per cycle
- Schemes: fixed priority, round robin, weighted round robin, time division
- Trade-off: fairness against hardware cost

![Arbitration schemes on the same requests.](img/arb-schemes.pdf){width=85%}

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

- **Fixed priority**, lowest index wins: `MASTER_D = 0`, data beats fetch
- The loop runs downwards, the lowest index is visited last and overwrites
- No clock, no state: synthesized as a **priority encoder**

![The arbiter as a priority encoder, for three masters.](img/arbiter.pdf){width=70%}

- Fixed priority can **starve** the others. Here this is fine: the LSU
  issues at most one transaction per instruction, so the IFU always gets
  its turn.

![Fixed priority versus round robin.](img/arb_policies.pdf)

## Per slave: arbiter, busy flag, request mux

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

- Outer loop (`genvar s`) **copies hardware**, inner loop (`int i`) builds the
  bits of one vector
- `SlaveBusy`: one transaction per slave at a time, keeps responses in order
- Request mux: `GrantM[s]` is one-hot, so the loop is a multiplexer.
  Defaults to zero: no latch, no stale address.

![`SlaveSel` and `SlaveReqM` hold the same bits seen from two sides.](img/xbar-arrays.pdf){width=85%}

| Signal | One per | Meaning |
|---|---|---|
| `SlaveSel[m]` | master | **where** master `m` wants to go |
| `SlaveReqM[s]` | slave | **who** asks slave `s` |
| `GrantM[s]` | slave | **who wins** slave `s` |

## Grant back to the master

```systemverilog
  always_comb begin
    NormalGnt = '0;
    for (int i = 0; i < NUM_MASTERS; i++)
      for (int j = 0; j < NUM_SLAVES; j++)
        if (GrantM[j][i] & SReq[j] & SGnt[j]) NormalGnt[i] = 1'b1;
  end
  assign MGnt = NormalGnt | ErrGnt;
```

- Master `i` gets `gnt` only if the arbiter chose it, the request went out
  (slave not busy) **and** the slave accepted
- Arbiter decision is not yet a grant: a winner may still wait

## Routing the responses

- OBI responses have **no ID**: `rvalid` and `rdata` simply arrive
- By then the master may already show a **new address**
- The crossbar must **remember** at the grant who owes whom an answer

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

- `PendSlave[m]`: binary index of the slave, `$clog2(5) = 3` bits
- The read multiplexer of a bus, but selected by a **register**, not by the
  address
- Works because each master has **one** outstanding transaction. A
  prefetcher would need a FIFO per master.

## Contention and unmapped addresses

![Both masters read the DMEM window in the same cycle.](img/xbar_contention.pdf)

- Cycle 1: both request, D is granted. Cycle 2: DMEM answers D, I blocked
  by `SlaveBusy`. Cycle 3: I granted. Cycle 4: DMEM answers I.
- Same slave: **4 cycles**. Different slaves: both done after **2 cycles**.
- Unmapped address: `DecErr = 1`, the **error responder** grants at once
  and answers one cycle later with zero data. The bus never **hangs** on a
  stray pointer.
