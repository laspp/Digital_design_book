"""The GPIO peripheral (HIPV-SoC rtl/periph/gpio.sv): the OBI slave
interface, the write path to the output register GPO, the registered input
pins GPI, and the read mux that answers in the response phase."""
from _boxes import new, box, text, arrow, line, GREY, INK, RED
from schemdraw import elements as elm


def draw():
    d = new()
    # --- OBI slave interface ---
    box(d, 2.0, 7.0, 4.0, 3.4, "", hot=True)
    text(d, (2.0, 8.2), "OBI slave", fontsize=10, color=RED)
    text(d, (2.0, 7.4), "Accept =", fontsize=9)
    text(d, (2.0, 6.9), "ObiReq & ObiGnt", fontsize=9)
    text(d, (2.0, 6.0), "ObiGnt = 1", fontsize=9)
    arrow(d, (-3.0, 7.0), (0.0, 7.0))
    text(d, (-3.2, 7.0), "ObiReq", fontsize=10, halign="right")
    # three flops: validreg, wereg, addrreg
    arrow(d, (4.0, 7.6), (7.0, 7.6))
    box(d, 8.4, 9.0, 2.8, 1.2, "validreg", size=9)
    box(d, 8.4, 7.6, 2.8, 1.2, "wereg", size=9)
    box(d, 8.4, 6.2, 2.8, 1.2, "addrreg", size=9)
    line(d, (5.5, 7.6), (5.5, 9.0)); arrow(d, (5.5, 9.0), (7.0, 9.0))
    line(d, (5.5, 7.6), (5.5, 6.2)); arrow(d, (5.5, 6.2), (7.0, 6.2))
    d.add(elm.Dot().at((5.5, 7.6)))
    text(d, (5.6, 8.0), "Accept", fontsize=8, color=GREY, halign="left")
    arrow(d, (9.8, 9.0), (12.0, 9.0), color=RED)
    text(d, (12.2, 9.0), "ObiRvalid", fontsize=10, halign="left", color=RED)
    arrow(d, (9.8, 7.6), (12.0, 7.6))
    text(d, (12.2, 7.6), "WeQ", fontsize=10, halign="left")
    arrow(d, (9.8, 6.2), (12.0, 6.2))
    text(d, (12.2, 6.2), "AddrQ", fontsize=10, halign="left")

    # --- write path ---
    arrow(d, (-3.0, 3.0), (3.0, 3.0))
    text(d, (-3.2, 3.3), "Accept, ObiWe,", fontsize=10, halign="right")
    text(d, (-3.2, 2.7), "ObiAddr[6:2] == GPO", fontsize=10, halign="right")
    box(d, 4.5, 3.0, 3.0, 1.4, "WrGpo", size=10)
    arrow(d, (6.0, 3.0), (9.4, 3.0))
    text(d, (7.7, 3.3), "en", fontsize=9)
    arrow(d, (-3.0, 1.0), (9.4, 1.0))
    text(d, (-3.2, 1.0), "ObiWdata & ByteMask", fontsize=10, halign="right")
    box(d, 11.0, 2.0, 3.2, 3.2, "gporeg", hot=True, size=10)
    arrow(d, (12.6, 2.0), (21.0, 2.0), color=RED)
    text(d, (21.2, 2.0), "GpioOut", fontsize=11, halign="left", color=RED)

    # --- input path ---
    arrow(d, (21.0, -1.0), (12.6, -1.0))
    text(d, (21.2, -1.0), "GpioIn", fontsize=11, halign="left")
    box(d, 11.0, -1.0, 3.2, 1.4, "gpireg", size=10)
    text(d, (11.0, -2.1), "registered once", fontsize=8, color=GREY)

    # --- read mux ---
    box(d, 5.0, -2.5, 2.4, 3.4, "read\nmux", size=10)
    d.add(elm.Dot().at((15.0, 2.0)))
    line(d, (15.0, 2.0), (15.0, 0.2)); line(d, (15.0, 0.2), (8.0, 0.2))
    arrow(d, (8.0, 0.2), (6.2, -1.6))
    text(d, (9.0, 0.55), "GPO", fontsize=8, color=GREY)
    line(d, (9.4, -1.0), (8.0, -1.0)); arrow(d, (8.0, -1.0), (6.2, -2.0))
    text(d, (8.5, -1.3), "GPI", fontsize=8, color=GREY)
    arrow(d, (5.0, -5.6), (5.0, -4.2))
    text(d, (5.0, -6.0), "AddrQ, ObiRvalid & ~WeQ", fontsize=9)
    arrow(d, (3.8, -2.5), (-3.0, -2.5), color=RED)
    text(d, (-3.2, -2.5), "ObiRdata", fontsize=10, halign="right", color=RED)
    return d
