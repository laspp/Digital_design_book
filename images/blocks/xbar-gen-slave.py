"""One copy of the per-slave generate loop of obi_xbar (label gen_slave): the
request vector, the arbiter, the request of the slave gated by SlaveBusy, and
the request mux that passes the address phase of the winner to the slave port.
Example: both masters want the DMEM, the arbiter grants master D."""
from schemdraw import elements as elm
from _boxes import new, box, text, arrow, line, GREY, INK, RED


def dashed(d, x0, y0, x1, y1):
    for a, b in [((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)),
                 ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))]:
        d.add(elm.Line().at(a).to(b).color(GREY).linestyle("--"))


def draw():
    d = new()
    dashed(d, 0.6, 10.6, 21.4, -4.2)
    text(d, (11.0, 11.2), "gen_slave[s]: one copy per slave, here s = SLAVE_DMEM",
         fontsize=10, color=GREY)

    # request vector of this slave
    arrow(d, (-4.0, 4.0), (1.0, 4.0))
    text(d, (0.2, 4.45), "MReq, SlaveSel, DecErr", fontsize=9, color=GREY, halign="right")
    box(d, 3.2, 4.0, 4.4, 1.8, "request vector", size=10)
    # to the arbiter
    arrow(d, (5.4, 4.0), (7.8, 4.0))
    text(d, (6.6, 3.3), "SlaveReqM[s]", fontsize=9)
    text(d, (6.6, 2.8), "= 2'b11", fontsize=9)
    box(d, 10.0, 4.0, 4.4, 1.8, "", size=10)
    text(d, (10.0, 4.35), "gen_slave[s].arb", fontsize=10)
    text(d, (10.0, 3.7), "obi_arbiter", fontsize=9, color=GREY)

    # request of the slave, gated by SlaveBusy
    d.add(elm.Dot().at((6.6, 4.0)))
    line(d, (6.6, 4.0), (6.6, 6.8))
    arrow(d, (6.6, 6.8), (14.6, 6.8))
    box(d, 16.8, 6.8, 4.4, 1.6, "|SlaveReqM & ~SlaveBusy", size=9)
    box(d, 16.8, 9.2, 4.4, 1.4, "SlaveBusy[s]", hot=True, size=10)
    arrow(d, (16.8, 8.5), (16.8, 7.6), color=RED)
    text(d, (19.3, 9.5), "set: SReq & SGnt", fontsize=8, color=RED, halign="left")
    text(d, (19.3, 8.9), "clear: SRvalid", fontsize=8, color=RED, halign="left")
    arrow(d, (19.0, 6.8), (23.6, 6.8))
    text(d, (23.9, 6.8), "SReq[s]", fontsize=11, halign="left")

    # grant selects the mux
    arrow(d, (10.0, 3.1), (10.0, -0.4), color=RED)
    text(d, (10.3, 1.6), "GrantM[s] = 2'b01", fontsize=9, color=RED, halign="left")
    box(d, 10.0, -2.0, 3.0, 3.2, "request\nmux", size=10)

    # address phases of both masters into the mux
    arrow(d, (-4.0, -1.3), (8.5, -1.3), color=RED)
    text(d, (1.0, -0.85), "master D: MAddr[0*32 +: 32], MWe, MBe, MWdata",
         fontsize=9, color=RED, halign="left")
    arrow(d, (-4.0, -2.7), (8.5, -2.7), color=GREY)
    text(d, (1.0, -3.15), "master I: MAddr[1*32 +: 32], MWe, MBe, MWdata",
         fontsize=9, color=GREY, halign="left")

    # winner to the slave port
    arrow(d, (11.5, -2.0), (23.6, -2.0), color=RED)
    text(d, (17.0, -1.5), "address phase of the winner", fontsize=9, color=RED)
    text(d, (23.9, -1.75), "SAddr[s*32 +: 32],", fontsize=10, halign="left")
    text(d, (23.9, -2.35), "SWe, SBe, SWdata", fontsize=10, halign="left")
    return d
