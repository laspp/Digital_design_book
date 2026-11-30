"""FPGA SoC development flow: partition, then the hardware and software
paths in parallel (each with its own steps), then integration and system
test, with feedback to the partition."""
from schemdraw import elements as elm
from _boxes import new, box, text, arrow, line, GREY, INK, RED

W, H = 7.4, 1.6
XH, XS, XC = 0.0, 11.0, 5.5       # hardware column, software column, centre


def step(d, x, y, title, sub, hot=False):
    box(d, x, y, W, H, f"{title}\n{sub}", hot=hot, size=10)


def draw():
    d = new()
    # partition
    box(d, XC, 14.2, 10.6, 1.7, "Partition the system\nwhich function in hardware, which in software?", size=11)
    text(d, (XH, 12.65), "Hardware path", fontsize=12, color=RED)
    text(d, (XS, 12.65), "Software path", fontsize=12, color=RED)
    arrow(d, (XH, 13.3), (XH, 12.9))
    arrow(d, (XS, 13.3), (XS, 12.9))

    ys = [11.0, 8.4, 5.8, 3.2, 0.6]
    hw = [("Select IP cores", "CPU, memory, UART, ..."),
          ("Design custom cores", "HDL, with a bus wrapper"),
          ("Assemble the platform", "top level, address map"),
          ("Simulate", "testbenches, unit and system"),
          ("Synthesize, place, route", "bitstream")]
    sw = [("Drivers and BSP", "one driver per peripheral"),
          ("Write the application", "C code"),
          ("Compile and link", "RISC-V GCC, linker script"),
          ("Memory image", ".hex or .bin")]
    for y, (t, s) in zip(ys, hw):
        step(d, XH, y, t, s)
    for y, (t, s) in zip(ys[1:], sw):
        step(d, XS, y, t, s)
    for a, b in zip(ys, ys[1:]):
        arrow(d, (XH, a - H / 2), (XH, b + H / 2))
    for a, b in zip(ys[1:], ys[2:]):
        arrow(d, (XS, a - H / 2), (XS, b + H / 2))

    # the hardware tells the software where the devices are
    xm = (XH + W / 2 + XS - W / 2) / 2
    line(d, (XH + W / 2, ys[2]), (xm, ys[2]), color=RED)
    line(d, (xm, ys[2]), (xm, ys[1]), color=RED)
    arrow(d, (xm, ys[1]), (XS - W / 2 - 0.1, ys[1]), color=RED)
    text(d, (xm, ys[2] - 0.55), "memory map", fontsize=9, color=RED)
    # the headings lead into the first step of each path
    arrow(d, (XH, 12.4), (XH, ys[0] + H / 2))
    arrow(d, (XS, 12.4), (XS, ys[1] + H / 2))

    # integrate and test
    box(d, XC, -2.6, 14.0, 1.7, "Integrate\nprogram the FPGA, load the memory image", size=11)
    arrow(d, (XH, ys[-1] - H / 2), (XH, -1.75))
    arrow(d, (XS, ys[-1] - H / 2 - 0.0), (XS, -1.75))
    box(d, XC, -5.6, 14.0, 1.7, "System-level test\nrun on the board, check the output", hot=True, size=11)
    arrow(d, (XC, -3.45), (XC, -4.75))

    # feedback: bug or too slow, go back
    xl = XH - W / 2 - 1.6
    line(d, (XC - 7.0, -5.6), (xl, -5.6), color=GREY)
    line(d, (xl, -5.6), (xl, 14.2), color=GREY)
    arrow(d, (xl, 14.2), (XC - 5.3 - 0.1, 14.2), color=GREY)
    text(d, (xl + 0.3, -4.5), "bug or too slow:\nfix, or partition again",
         fontsize=9, color=GREY, halign="left")
    return d
