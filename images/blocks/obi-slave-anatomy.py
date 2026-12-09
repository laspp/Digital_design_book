"""Anatomy of an OBI slave peripheral in HIPV: the OBI slave interface
(accept, captured write flag and register index, response one cycle later),
the write decoder, the registers, the custom logic, and the read mux.
Same structure in gpio.sv, timer.sv and uart.sv."""
from _boxes import new, box, text, arrow, line, GREY, INK, RED


def draw():
    d = new()
    # bus side labels
    text(d, (-0.2, 4.3), "ObiReq, ObiAddr,", fontsize=10, halign="right")
    text(d, (-0.2, 3.7), "ObiWe, ObiBe, ObiWdata", fontsize=10, halign="right")
    arrow(d, (0.0, 4.0), (2.0, 4.0))
    text(d, (-0.2, 1.0), "ObiGnt = 1", fontsize=10, halign="right")
    arrow(d, (2.0, 1.0), (0.0, 1.0))
    text(d, (-0.2, -2.0), "ObiRvalid, ObiRdata", fontsize=10, halign="right")
    arrow(d, (2.0, -2.0), (0.0, -2.0), color=RED)

    # OBI slave interface
    box(d, 4.0, 1.0, 4.0, 7.0, "", hot=True)
    text(d, (4.0, 3.6), "OBI slave", fontsize=11, color=RED)
    text(d, (4.0, 3.0), "interface", fontsize=11, color=RED)
    text(d, (4.0, 1.6), "Accept =", fontsize=9)
    text(d, (4.0, 1.1), "ObiReq & ObiGnt", fontsize=9)
    text(d, (4.0, 0.0), "WeQ, AddrQ", fontsize=9)
    text(d, (4.0, -0.5), "ObiRvalid", fontsize=9)
    text(d, (4.0, -1.0), "(one cycle later)", fontsize=9, color=GREY)

    # write decoder -> registers
    arrow(d, (6.0, 4.0), (8.0, 4.0))
    box(d, 10.0, 4.0, 4.0, 1.8, "write decoder", size=10)
    text(d, (10.0, 5.3), "address phase", fontsize=9, color=GREY)
    arrow(d, (12.0, 4.0), (14.0, 4.0))
    text(d, (13.0, 4.3), "Wr*", fontsize=9)
    box(d, 16.0, 2.0, 4.0, 5.8, "registers", size=11)
    text(d, (16.0, 5.3), "register map", fontsize=9, color=GREY)

    # custom logic and pins
    arrow(d, (18.0, 3.0), (20.0, 3.0))
    arrow(d, (20.0, 1.0), (18.0, 1.0))
    box(d, 22.0, 2.0, 4.0, 3.6, "custom logic", size=11)
    text(d, (22.0, 0.6), "counter, UART, ...", fontsize=9, color=GREY)
    arrow(d, (24.0, 2.6), (26.0, 2.6))
    arrow(d, (26.0, 1.4), (24.0, 1.4))
    text(d, (26.3, 2.0), "pins", fontsize=11, halign="left")

    # read mux, response phase
    line(d, (16.0, -0.9), (16.0, -2.0))
    arrow(d, (16.0, -2.0), (12.0, -2.0))
    box(d, 10.0, -2.0, 4.0, 1.8, "read mux", size=10, hot=False)
    text(d, (10.0, -3.3), "response phase, by AddrQ", fontsize=9, color=GREY)
    arrow(d, (8.0, -2.0), (6.0, -2.0), color=RED)
    arrow(d, (6.0, 0.0), (8.0, -1.4))
    return d
