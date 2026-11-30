"""HIPV SoC (HIPV-SoC rtl/top/hipv_soc.sv): the core with its instruction and
data OBI masters, the 2 x 5 crossbar, and the five slaves. The slaves are
drawn dashed: they are described in later chapters."""
from _boxes import new, box, text, arrow, line, GREY, INK, RED


def draw():
    d = new()
    # core
    box(d, 0, 0, 5.0, 9.0, "")
    text(d, (0, 3.4), "hipv_core", fontsize=12)
    box(d, 0, 1.0, 3.6, 1.5, "IFU", size=11)
    box(d, 0, -1.6, 3.6, 1.5, "LSU", size=11)
    # crossbar
    box(d, 10.5, 0, 3.2, 13.6, "")
    text(d, (10.5, 0.4), "obi_xbar", fontsize=12)
    text(d, (10.5, -0.5), "2 x 5", fontsize=10, color=GREY)
    # masters -> crossbar
    arrow(d, (2.5, 1.0), (8.9, 1.0), color=INK)
    text(d, (5.7, 1.55), "instruction port (OBI)", fontsize=10, color=GREY)
    arrow(d, (2.5, -1.6), (8.9, -1.6), color=INK)
    text(d, (5.7, -1.05), "data port (OBI)", fontsize=10, color=GREY)
    # slaves
    rows = [("IMEM window", 5.6), ("DMEM window", 2.8), ("UART", 0.0), ("Timer", -2.8), ("GPIO", -5.6)]
    for name, y in rows:
        box(d, 19.0, y, 4.2, 1.7, name, dashed=True, size=11)
        arrow(d, (12.1, y), (16.9, y), color=INK)
    # one RAM behind two windows
    box(d, 19.0, 4.2, 5.6, 5.2, "", dashed=True)
    text(d, (22.9, 7.3), "one RAM", fontsize=10, color=GREY)
    # external pins of the peripherals
    for (y, label) in ((0.0, "Tx, Rx"), (-2.8, "TimerOverflow"), (-5.6, "GpioIn, GpioOut")):
        arrow(d, (21.1, y), (24.2, y), color=GREY)
        text(d, (24.4, y), label, halign="left", fontsize=10, color=GREY)
    text(d, (19.0, -7.7), "slaves: described in later chapters", fontsize=10, color=GREY)
    return d
