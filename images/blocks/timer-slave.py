"""The timer peripheral (HIPV-SoC rtl/periph/timer.sv): the CONF register
controls a 64-bit counter, the two compare registers feed a comparator that
drives the Overflow level, and the read mux returns any of the five
registers. The OBI slave interface is the same as in the GPIO."""
from _boxes import new, box, text, arrow, line, GREY, INK, RED
from schemdraw import elements as elm


def draw():
    d = new()
    # write side: three writable registers
    text(d, (-0.2, 9.3), "MaskedWdata,", fontsize=10, halign="right")
    text(d, (-0.2, 8.7), "WrConf, WrCmpLo, WrCmpHi", fontsize=10, halign="right")
    arrow(d, (0.0, 9.0), (1.4, 9.0))
    line(d, (1.4, 9.0), (1.4, 3.0))
    for y in (7.0, 5.0, 3.0):
        arrow(d, (1.4, y), (3.0, y))
    box(d, 4.5, 7.0, 3.0, 1.4, "Conf", hot=True, size=10)
    box(d, 4.5, 5.0, 3.0, 1.4, "CmpHi", size=10)
    box(d, 4.5, 3.0, 3.0, 1.4, "CmpLo", size=10)

    # counter
    arrow(d, (6.0, 7.3), (10.0, 7.3))
    text(d, (8.0, 7.6), "Conf[0]: en", fontsize=9)
    arrow(d, (6.0, 6.7), (10.0, 6.7))
    text(d, (8.0, 6.35), "Conf[1]: clear", fontsize=9)
    box(d, 12.0, 7.0, 4.0, 2.0, "counter #(64)", size=10)
    arrow(d, (14.0, 7.0), (17.4, 7.0))
    text(d, (15.7, 7.3), "Count", fontsize=9)

    # comparator
    line(d, (6.0, 5.0), (8.0, 5.0)); line(d, (6.0, 3.0), (8.0, 3.0))
    line(d, (8.0, 5.0), (8.0, 3.0)); d.add(elm.Dot().at((8.0, 4.0)))
    arrow(d, (8.0, 4.0), (10.0, 4.0))
    text(d, (9.0, 4.35), "{CmpHi, CmpLo}", fontsize=9)
    box(d, 12.0, 4.0, 4.0, 2.0, "Count >=", size=10)
    line(d, (16.2, 7.0), (16.2, 5.6)); d.add(elm.Dot().at((16.2, 7.0)))
    line(d, (16.2, 5.6), (12.0, 5.6)); arrow(d, (12.0, 5.6), (12.0, 5.0))
    arrow(d, (14.0, 4.0), (20.0, 4.0), color=RED)
    text(d, (20.2, 4.0), "Overflow (level)", fontsize=11, halign="left", color=RED)

    # read mux
    box(d, 19.0, 9.0, 2.4, 3.4, "read\nmux", size=10)
    arrow(d, (17.4, 7.0), (17.8, 8.0))
    text(d, (19.0, 6.7), "CONF, COUNT_LO, COUNT_HI,\nCMP_LO, CMP_HI", fontsize=9,
         color=GREY)
    arrow(d, (20.2, 9.0), (23.0, 9.0), color=RED)
    text(d, (23.2, 9.0), "ObiRdata", fontsize=11, halign="left", color=RED)
    return d
