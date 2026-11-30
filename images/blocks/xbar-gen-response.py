"""One copy of the response generate loop of obi_xbar (label gen_response):
the pending slave register of master m, loaded at the grant, selects which
slave's rvalid and rdata reach the master. Example: master D was granted the
DMEM, so PendSlave[0] = SLAVE_DMEM and the DMEM response goes to master D."""
from schemdraw import elements as elm
from _boxes import new, box, text, arrow, line, GREY, INK, RED

SLAVES = ["IMEM", "DMEM", "UART", "Timer", "GPIO"]
YS = [3.0, 1.5, 0.0, -1.5, -3.0]
OWES = 1                     # PendSlave[m]: the DMEM


def dashed(d, x0, y0, x1, y1):
    for a, b in [((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)),
                 ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))]:
        d.add(elm.Line().at(a).to(b).color(GREY).linestyle("--"))


def draw():
    d = new()
    dashed(d, 0.6, 9.4, 13.4, -4.6)
    text(d, (7.0, 10.0), "gen_response[m]: one copy per master, here m = MASTER_D",
         fontsize=10, color=GREY)

    # responses of all slaves into the mux
    for s, (n, y) in enumerate(zip(SLAVES, YS)):
        c = RED if s == OWES else GREY
        text(d, (0.2, y + 0.3), f"{n}: SRvalid[{s}], SRdata[{s}*32 +: 32]",
             fontsize=9, color=c, halign="right")
        arrow(d, (-6.6, y), (7.5, y), color=c)
    box(d, 9.0, 0.0, 3.0, 8.0, "response\nmux", size=10)

    # pending slave register, loaded at the grant
    box(d, 9.0, 7.0, 4.4, 1.8, "", hot=True)
    text(d, (9.0, 7.35), f"PendSlave[m] = {OWES} (DMEM)", fontsize=10, color=RED)
    text(d, (9.0, 6.65), "PendValid[m] = 1", fontsize=10, color=RED)
    arrow(d, (9.0, 6.1), (9.0, 4.0), color=RED)
    text(d, (9.3, 5.0), "select", fontsize=9, color=RED, halign="left")
    arrow(d, (-6.6, 7.0), (6.8, 7.0))
    text(d, (0.2, 7.3), "on NormalGnt[m]:", fontsize=9, color=GREY, halign="right")
    text(d, (0.2, 6.7), "index of the granted slave", fontsize=9, color=GREY, halign="right")

    # to the master
    arrow(d, (10.5, 0.0), (16.0, 0.0), color=RED)
    text(d, (16.3, 0.3), "MRvalid[m] = PendValid[m] & SRvalid[PendSlave[m]]",
         fontsize=10, halign="left", color=RED)
    text(d, (16.3, -0.3), "MRdata[m*32 +: 32] = SRdata[PendSlave[m]*32 +: 32]",
         fontsize=10, halign="left", color=RED)
    return d
