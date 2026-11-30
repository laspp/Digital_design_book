"""Basic SoC: masters, a bus with address decoder and read-data
multiplexer, slaves, and a bridge to a slower peripheral bus."""
from _boxes import new, box, text, arrow, line, GREY, INK, RED


def draw():
    d = new()
    # masters
    box(d, 0, 3.0, 4.0, 1.6, "Master\nCPU", hot=True)
    box(d, 0, -1.0, 4.0, 1.6, "Master\nDMA")
    # interconnect
    box(d, 8.5, 1.0, 5.0, 8.4, "")
    text(d, (8.5, 4.6), "Interconnect", fontsize=12)
    box(d, 8.5, 2.2, 3.8, 1.5, "address\ndecoder", size=11)
    box(d, 8.5, -0.8, 3.8, 1.5, "read data\nmux", size=11)
    # slaves
    box(d, 17.5, 4.2, 4.0, 1.4, "Memory", )
    box(d, 17.5, 1.8, 4.0, 1.4, "Accelerator")
    box(d, 17.5, -0.6, 4.0, 1.4, "Bridge")
    box(d, 24.0, -0.6, 4.4, 1.4, "Peripherals\nUART, GPIO", dashed=True, size=10)
    for y in (3.0, -1.0):
        arrow(d, (2.0, y), (6.0, y))
    for y in (4.2, 1.8, -0.6):
        arrow(d, (11.0, y), (15.5, y))
        arrow(d, (15.5, y - 0.35), (11.0, y - 0.35), color=GREY)
    arrow(d, (19.5, -0.6), (21.8, -0.6))
    text(d, (4.0, 3.6), "address,\ncontrol", color=GREY, fontsize=9)
    text(d, (13.2, 5.2), "select, data", color=GREY, fontsize=9)
    text(d, (13.2, -1.5), "read data", color=GREY, fontsize=9)
    text(d, (20.7, -0.05), "slower bus", color=GREY, fontsize=10)
    return d
