# Memory of the HIPV SoC

## Describing a RAM

A RAM is described by its depth, `2**ADDR_WIDTH` words, its width, `DATA_WIDTH`, and its number of ports. Two further properties matter. Read timing tells whether reads are synchronous or asynchronous, while writes are always synchronous. Read-during-write behavior tells what a port returns when it writes and reads the same address in the same cycle. The memory of HIPV has 16 384 words of 32 bits, two ports and a synchronous read. In SystemVerilog the storage is declared as an array.

```systemverilog
  logic [DATA_WIDTH-1:0] mem [0:2**ADDR_WIDTH-1];
```

We do not instantiate memory primitives directly. Synthesis recognizes the pattern in the code and chooses the hardware that implements it, which is called inference.

## Storage in an FPGA

An FPGA offers three kinds of storage, compared in the table below.

| | Flip-flops | Distributed RAM | Block RAM |
|---|---|---|---|
| Built from | CLB flip-flops | SLICEM LUTs | dedicated blocks |
| Unit | 1 bit | 64 x 1 per LUT6 | 36 Kb |
| Read | any time | asynchronous | synchronous |
| Ports | unlimited reads | 1 write, few reads | 2 |
| xc7a100t | 126 800 | up to 1 188 Kb | 135 x 36 Kb |

When choosing among them, read timing decides first and size second. The register file, 32 words of 32 bits with two asynchronous reads, goes into distributed RAM or flip-flops. Pipeline registers are flip-flops. The main memory of 64 KiB goes into block RAM, where it occupies 16 RAMB36 blocks.

## Inferring block RAM

To be inferred as block RAM, a memory must have a registered read, no reset on the array and at most two ports.

```systemverilog
    always_ff @(posedge clock) begin
        if (we_a) mem[addr_a] <= datain_a;
        data_a <= mem[addr_a];           // registered read
    end
```

Both assignments are nonblocking, so the read sees the old word at the address being written. This behavior is called read-first.

![Read-first behaviour of a single port.](img/bram_read_first.pdf)

The figure below shows the three common organizations of a RAM: single-port, simple dual-port and true dual-port.

![Single-port, simple dual-port and true dual-port RAM.](img/ram-primitives.pdf){width=85%}

A true dual-port RAM has two complete ports on one array, each described by its own process.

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

If both ports write the same address in the same cycle, the result is undefined, so the design must avoid it. The call `$readmemh` loads the initial contents from a file. In the FPGA these contents go into the bitstream, so the FPGA starts with the program already in memory, and the simulation reads the same file. Note that a memory with an asynchronous read, such as `assign dataout = mem[addr]`, cannot be implemented in block RAM.

## One RAM, two windows

The core needs to fetch instructions and access data at the same time. The table below shows how well each RAM organization supports this.

| Primitive | Verdict |
|---|---|
| single-port | fetch and data take turns on every access |
| simple dual-port | one read port: a load and a fetch collide |
| true dual-port | **used**: fetch on port A, load/store on port B |

HIPV therefore uses a single true dual-port RAM, shown in the figure below. The IMEM window at `0x0000_0000` reaches it through port A, and the DMEM window at `0x1000_0000` through port B.

![The unified memory `obi_ram`: one true dual-port RAM behind two OBI slave ports.](img/obi-ram.pdf){width=80%}

Both windows use `ObiAddr[15:2]` as the word address, so the same offset in either window refers to the same word. The memory is thus a von Neumann memory, with a single image in which a `lw` can read constants stored in the code, and yet fetches and data accesses run in parallel. Because the IFU never writes, two writes to the same word can never collide.

## The OBI port controller `obi_ram_port`

Between the bus and each raw RAM port sits the port controller `obi_ram_port`. Unlike the peripherals, it needs a state machine, because a byte store takes two RAM cycles. The RAM primitive has only one write enable per word, so `sb` and `sh` are implemented as a read-modify-write. The controller reads the old word, merges the new bytes into it with `(old & ~mask) | (new & mask)` and writes the result back.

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

As a result, word accesses and sub-word stores take different times, as the table below shows.

| Access | Response after grant |
|---|---|
| `lw`, `sw` | 1 cycle |
| `sb`, `sh` | 2 cycles |

## From program to bitstream

The program is compiled into an ELF file, converted into a raw binary and then into a memory image with one hexadecimal word per line.

```sh
riscv32-unknown-elf-objcopy -O binary prog.elf prog.bin
python3 scripts/mkmem.py --bin prog.bin -o mem_init.hex --words 16384
```

The script `mkmem.py` writes one word per line, pads the image to the size of the memory and refuses an image that does not fit. The memory is then instantiated as `obi_ram #(.INIT_FILE("mem_init.hex"))`, which synthesis maps to 16 RAMB36 blocks in true dual-port mode.

The memory has a few known simplifications. Byte and halfword stores cost an extra cycle, which could be avoided by using the byte write enables of the block RAM. Each port handles at most one access every two cycles. There is no memory protection, so a program can overwrite its own code.
