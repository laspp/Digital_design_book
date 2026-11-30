"""The fixed-priority arbiter of HIPV (HIPV-SoC rtl/interconnect/obi_arbiter.sv),
drawn for three masters as the priority encoder it synthesizes to: master i is
granted when it requests and no master with a lower index requests.
Example: Req = 3'b110 gives Grant = 3'b010."""
from schemdraw import elements as elm, logic
from _boxes import new, text, line, arrow, GREY, INK, RED

REQ = [0, 1, 1]
GNT = [0, 1, 0]
YR = [4.0, 1.0, -2.5]         # rows of Req[0], Req[1], Req[2]
XG = 9.0                      # gate inputs
XT = [3.0, 4.6]               # vertical taps of Req[0] and Req[1]


def col(v, hot=False):
    return RED if hot else (INK if v else GREY)


def draw():
    d = new()
    for i, y in enumerate(YR):
        text(d, (-0.3, y), f"Req[{i}] = {REQ[i]}", fontsize=11, halign="right",
             color=col(REQ[i]))
    # Grant[0] = Req[0]: a plain wire
    line(d, (0.0, YR[0]), (XG + 2.2, YR[0]), color=col(REQ[0]))
    arrow(d, (XG + 2.2, YR[0]), (XG + 4.6, YR[0]), color=col(GNT[0], GNT[0]))
    text(d, (XG + 4.9, YR[0]), f"Grant[0] = {GNT[0]}", halign="left", fontsize=11,
         color=col(GNT[0], GNT[0]))

    # Grant[1] = Req[1] & ~Req[0]
    g1 = d.add(logic.And(inputs=2, inputnots=[2]).anchor("in1").at((XG, YR[1])))
    line(d, (0.0, YR[1]), (XG, YR[1]), color=col(REQ[1]))
    # Grant[2] = Req[2] & ~Req[1] & ~Req[0]
    g2 = d.add(logic.And(inputs=3, inputnots=[2, 3]).anchor("in1").at((XG, YR[2])))
    line(d, (0.0, YR[2]), (XG, YR[2]), color=col(REQ[2]))

    # taps: Req[0] blocks masters 1 and 2, Req[1] blocks master 2
    for tap, src, dsts in [(XT[0], 0, [g1.in2, g2.in3]), (XT[1], 1, [g2.in2])]:
        c = col(REQ[src])
        d.add(elm.Dot().at((tap, YR[src])).color(c))
        low = min(p[1] for p in dsts)
        line(d, (tap, YR[src]), (tap, low), color=c)
        for p in dsts:
            d.add(elm.Dot().at((tap, p[1])).color(c)) if p[1] != low else None
            line(d, (tap, p[1]), (p[0], p[1]), color=c)

    for i, g in [(1, g1), (2, g2)]:
        c = col(GNT[i], GNT[i])
        arrow(d, g.out, (XG + 4.6, g.out[1]), color=c)
        text(d, (XG + 4.9, g.out[1]), f"Grant[{i}] = {GNT[i]}", halign="left",
             fontsize=11, color=c)

    text(d, (6.5, -5.6),
         "master i wins when it requests and no lower index requests: no clock, no state",
         fontsize=10, color=GREY)
    return d
