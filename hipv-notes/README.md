# Digital Design: the HIPV SoC (lecture notes)

Lecture notes for the HIPV part of the course Digital Design: the HIPV
RISC-V core and the system on chip built around it. The notes are written
in continuous prose, in the same style as the companion notes
*Designing Digital Devices*, and build on the earlier course material at
<https://laspp.github.io/digital_design/>.

These notes are a standalone document. They do not share files with the
course book in the parent directory.

## Table of Contents

- [Introduction](./00-introduction.md)

### Part I: SystemVerilog in a nutshell
- [1.1 SystemVerilog for the HIPV SoC](./01-sv-nutshell.md)

### Part II: The HIPV core
- [2.1 The five-stage pipeline and the valid/ready handshake](./02-pipeline.md)
- [2.2 Instruction fetch unit (IFU)](./03-ifu.md)
- [2.3 Instruction decode unit (IDU)](./04-idu.md)
- [2.4 Integer execution unit (IEU)](./05-ieu.md)
- [2.5 Load/store unit (LSU)](./06-lsu.md)
- [2.6 Writeback unit (WBU)](./07-wbu.md)
- [2.7 Pipeline hazards and the core top level](./08-hazards.md)

### Part III: The HIPV system on chip
- [3.1 SoC development and on-chip communication](./09-soc-intro.md)
- [3.2 OBI protocol](./10-obi.md)
- [3.3 HIPV SoC platform and memory-mapped I/O](./11-hipv-soc.md)
- [3.4 OBI crossbar](./12-crossbar.md)
- [3.5 Peripherals as OBI slaves: GPIO, timer, UART](./13-slaves.md)
- [3.6 Memory of the HIPV SoC](./14-memory.md)

- [Summary](./98-summary.md)

### Appendix
- [A. Address map and register maps](./15-appendix.md)
- [References](./99-refs.md)

## Building the PDF

```sh
./build.sh          # produces hipv-notes.pdf
```

Requires `pandoc` (3.x) and `xelatex`. All figures are in `img/` as PDF.
