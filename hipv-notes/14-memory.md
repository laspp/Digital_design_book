# Memory of the HIPV SoC

## Describing a RAM

- **Depth** (`2**ADDR_WIDTH` words), **width** (`DATA_WIDTH`), **ports**
- **Read timing**: synchronous or asynchronous (writes are always synchronous)
- **Read during write**: what a port returns when it writes the same address
- HIPV memory: 16 384 words of 32 bits, 2 ports, synchronous read

```systemverilog
  logic [DATA_WIDTH-1:0] mem [0:2**ADDR_WIDTH-1];
```

- Synthesis **recognizes** the pattern and chooses the hardware: **inference**

## Storage in an FPGA

| | Flip-flops | Distributed RAM | Block RAM |
|---|---|---|---|
| Built from | CLB flip-flops | SLICEM LUTs | dedicated blocks |
| Unit | 1 bit | 64 x 1 per LUT6 | 36 Kb |
| Read | any time | asynchronous | synchronous |
| Ports | unlimited reads | 1 write, few reads | 2 |
| xc7a100t | 126 800 | up to 1 188 Kb | 135 x 36 Kb |

- Read timing decides first, size second:
  - register file (32 x 32, two async reads): distributed RAM or flip-flops
  - pipeline registers: flip-flops
  - main memory (64 KiB): block RAM, 16 x RAMB36

## Inferring block RAM

```systemverilog
    always_ff @(posedge clock) begin
        if (we_a) mem[addr_a] <= datain_a;
        data_a <= mem[addr_a];           // registered read
    end
```

- Registered read, **no reset** on the array, at most **two** ports
- Both assignments nonblocking: the read sees the old word, **read-first**

![Read-first behaviour of a single port.](img/bram_read_first.pdf)

![Single-port, simple dual-port and true dual-port RAM.](img/ram-primitives.pdf){width=85%}

```systemverilog
    always_ff @(posedge clock) begin     // port A
        if (we_a) mem[addr_a] <= datain_a;
        data_a <= mem[addr_a];
    end
    always_ff @(posedge clock) begin     // port B
        if (we_b) mem[addr_b] <= datain_b;
        data_b <= mem[addr_b];
    end

    initial if (INIT_FILE != "") $readmemh(INIT_FILE, mem);
```

- **True dual-port**: two complete ports on one array
- Both ports writing the same address: undefined, the design avoids it
- `$readmemh`: contents go into the **bitstream**, the FPGA starts with the
  program already in memory. Simulation reads the same file.
- An `assign dataout = mem[addr]` (asynchronous read) **cannot** be block RAM

## One RAM, two windows

| Primitive | Verdict |
|---|---|
| single-port | fetch and data take turns on every access |
| simple dual-port | one read port: a load and a fetch collide |
| true dual-port | **used**: fetch on port A, load/store on port B |

![The unified memory `obi_ram`: one true dual-port RAM behind two OBI slave ports.](img/obi-ram.pdf){width=80%}

- IMEM `0x0000_0000` through port A, DMEM `0x1000_0000` through port B
- Both use `ObiAddr[15:2]`: same offset means the **same word**
- **Von Neumann** (one image, `lw` reads constants in code), yet fetch and
  data run **in parallel**
- The IFU never writes, so two writes to one word cannot collide

## The OBI port controller `obi_ram_port`

- Sits between the bus and one raw RAM port
- Needs a state machine, unlike the peripherals: a byte store takes **two**
  RAM cycles
- **Read-modify-write** for `sb`, `sh` (the RAM primitive has one write
  enable per word):
  1. read the old word
  2. merge: `(old & ~mask) | (new & mask)`
  3. write it back

![ASM chart of `obi_ram_port`.](img/obi-ram-port-asm.pdf){width=80%}

```systemverilog
  always_comb
    case (State)
      IDLE:    if (~AcceptQ) NextState = IDLE;
               else if (ObiWe & (ObiBe != 4'b1111)) NextState = RMW;
               else NextState = RESP;
      RMW:     NextState = RESP;
      default: NextState = IDLE;
    endcase

  always_comb
    if (State == IDLE) begin
      RamAddr  = ObiAddr[ADDR_WIDTH+1:2];
      RamWdata = ObiWdata;
      RamWe    = AcceptQ & ObiWe & (ObiBe == 4'b1111);
    end else begin
      RamAddr  = AddrQ;
      RamWdata = (RamRdata & ~ByteMaskQ) | (WdataQ & ByteMaskQ);
      RamWe    = (State == RMW);
    end

  assign ObiGnt    = (State == IDLE);
  assign ObiRvalid = (State == RESP);
  assign ObiRdata  = SubWordQ ? 32'b0 : RamRdata;
```

![A load, a word store and a byte store.](img/ram_port_timing.pdf)

| Access | Response after grant |
|---|---|
| `lw`, `sw` | 1 cycle |
| `sb`, `sh` | 2 cycles |

## From program to bitstream

```sh
riscv32-unknown-elf-objcopy -O binary prog.elf prog.bin
python3 scripts/mkmem.py --bin prog.bin -o mem_init.hex --words 16384
```

- `mkmem.py`: one hex word per line, padded, refuses an image that does not fit
- `obi_ram #(.INIT_FILE("mem_init.hex"))`: 16 x RAMB36 in TDP mode

**Known simplifications** (and project ideas)

- `sb`, `sh` cost an extra cycle: use the byte write enables of the BRAM
- one access per two cycles per port
- no protection: a program can overwrite its own code
