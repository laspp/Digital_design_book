"""Arbitration in general: several requesters share one resource. Each raises
a request, the arbiter looks at all requests in the same cycle and raises at
most one grant. Example: masters 1 and 2 request, master 1 is granted."""
from _boxes import new, box, text, arrow, line, GREY, INK, RED

YS = [3.0, 0.0, -3.0]
REQ = [0, 1, 1]
GNT = [0, 1, 0]


def draw():
    d = new()
    for m, y in enumerate(YS):
        box(d, 0.0, y, 3.0, 1.8, f"master {m}", hot=bool(GNT[m]), size=11)
        # request to the arbiter, grant back
        rc = INK if REQ[m] else GREY
        arrow(d, (1.5, y + 0.4), (6.5, y + 0.4), color=rc)
        text(d, (4.0, y + 0.85), f"Req[{m}] = {REQ[m]}", fontsize=9, color=rc)
        gc = RED if GNT[m] else GREY
        arrow(d, (6.5, y - 0.4), (1.5, y - 0.4), color=gc)
        text(d, (4.0, y - 0.85), f"Grant[{m}] = {GNT[m]}", fontsize=9, color=gc)
    box(d, 8.5, 0.0, 4.0, 8.4, "", size=11)
    text(d, (8.5, 0.6), "arbiter", fontsize=12)
    text(d, (8.5, -0.2), "policy", fontsize=10, color=GREY)
    # the winner's request goes to the shared resource
    arrow(d, (10.5, 0.0), (14.5, 0.0), color=RED)
    text(d, (12.5, 0.5), "winner only", fontsize=9, color=RED)
    box(d, 17.0, 0.0, 5.0, 2.0, "shared resource\n(one slave)", size=11)
    text(d, (8.5, -5.3), "Req = 3'b110 in, Grant = 3'b010 out: at most one grant per cycle",
         fontsize=10, color=GREY)
    return d
