"""Inside obi_xbar (HIPV-SoC rtl/interconnect/obi_xbar.sv): one decoder per
master, one arbiter and request mux per slave, and the pending-slave
registers that route each response back to its master."""
from schemdraw import elements as elm
from _boxes import new, box, text, arrow, line, GREY, INK, RED

SLAVES = ["IMEM", "DMEM", "UART", "Timer", "GPIO"]
YS = [6.0, 3.0, 0.0, -3.0, -6.0]
XD, XI = 9.4, 10.6          # vertical select buses of master D and master I


def draw():
    d = new()
    # masters and decoders
    box(d, 0, 1.8, 3.0, 1.5, "master D\n(LSU)", hot=True, size=11)
    box(d, 0, -1.8, 3.0, 1.5, "master I\n(IFU)", size=11)
    box(d, 5.2, 1.8, 2.8, 1.5, "decoder", size=11)
    box(d, 5.2, -1.8, 2.8, 1.5, "decoder", size=11)
    arrow(d, (1.5, 1.8), (3.8, 1.8))
    arrow(d, (1.5, -1.8), (3.8, -1.8))
    # select buses
    line(d, (6.6, 1.8), (XD, 1.8), color=RED)
    line(d, (XD, 6.35), (XD, -5.65), color=RED)
    d.add(elm.Dot().at((XD, 1.8)).color(RED))
    line(d, (6.6, -1.8), (XI, -1.8), color=INK)
    line(d, (XI, 5.65), (XI, -6.35), color=INK)
    d.add(elm.Dot().at((XI, -1.8)).color(INK))
    # per-slave arbiter + request mux
    for name, y in zip(SLAVES, YS):
        box(d, 16.4, y, 4.8, 1.7, "arbiter\n+ request mux", size=10)
        arrow(d, (XD, y + 0.35), (14.0, y + 0.35), color=RED)
        arrow(d, (XI, y - 0.35), (14.0, y - 0.35))
        d.add(elm.Dot().at((XD, y + 0.35)).color(RED))
        d.add(elm.Dot().at((XI, y - 0.35)).color(INK))
        arrow(d, (18.8, y), (21.4, y))
        text(d, (23.0, y), name, halign="left", fontsize=11)
    text(d, (XD - 0.3, 7.2), "slave select, D", fontsize=9, color=RED)
    text(d, (XI + 1.6, -7.3), "slave select, I", fontsize=9, color=INK)
    # response path
    box(d, 9.0, -10.0, 9.0, 1.7, "pending slave registers\n(one per master)", hot=True, size=10)
    for y in YS:
        line(d, (25.4, y), (26.6, y), color=GREY)
        d.add(elm.Dot().at((26.6, y)).color(GREY))
    line(d, (26.6, YS[0]), (26.6, -10.0), color=GREY)
    arrow(d, (26.6, -10.0), (13.5, -10.0), color=GREY)
    # back to the masters: I from below, D through one branch on the left
    line(d, (4.5, -10.0), (-2.4, -10.0), color=GREY)
    d.add(elm.Dot().at((0.0, -10.0)).color(GREY))
    arrow(d, (0.0, -10.0), (0.0, -2.55), color=GREY)
    line(d, (-2.4, -10.0), (-2.4, 1.8), color=GREY)
    arrow(d, (-2.4, 1.8), (-1.5, 1.8), color=GREY)
    text(d, (19.0, -8.8), "rvalid, rdata", fontsize=9, color=GREY)
    # boundary of obi_xbar: core on the left, slaves on the right
    for x in (2.65, 20.1):
        d.add(elm.Line().at((x, 8.6)).to((x, -11.4)).color(GREY).linestyle("--"))
    text(d, (0.0, 8.6), "hipv_core", fontsize=11, color=GREY)
    text(d, (11.4, 8.6), "obi_xbar", fontsize=11, color=GREY)
    text(d, (23.6, 8.6), "slaves", fontsize=11, color=GREY)
    return d
