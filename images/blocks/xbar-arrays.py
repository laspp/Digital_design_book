"""SlaveSel (one row per master, one bit per slave) and SlaveReqM (one row
per slave, one bit per master) are the same bits seen from two sides. Example:
master D stores to the GPIO while master I fetches from IMEM."""
from schemdraw import elements as elm, flow
from _boxes import new, text, arrow, GREY, INK, RED, RED_FILL, FILL
from _style import block

W, H = 1.5, 0.95
SLAVES = ["IMEM", "DMEM", "UART", "Timer", "GPIO"]


def cell(d, x, y, bit):
    el = flow.Box(w=W, h=H).at((x, y)).anchor("center")
    el = block(el, fill=RED_FILL, edge=RED) if bit else block(el)
    d.add(el)
    text(d, (x, y), str(bit), fontsize=12, color=RED if bit else INK)


def draw():
    d = new()
    # left: SlaveSel[m], rows = masters, columns = slaves
    x0, y0 = 3.0, 3.0
    text(d, (x0 + 2 * W, y0 + 2.6), "SlaveSel[m]", fontsize=13, color=RED)
    for j, n in enumerate(SLAVES):
        text(d, (x0 + j * W, y0 + 1.15), n, fontsize=9, color=GREY)
    rows = {"D": [0, 0, 0, 0, 1], "I": [1, 0, 0, 0, 0]}
    for r, (m, bits) in enumerate(rows.items()):
        y = y0 - r * H * 1.2
        text(d, (x0 - 1.4, y), f"m = {m}", fontsize=11, halign="right")
        for j, b in enumerate(bits):
            cell(d, x0 + j * W, y, b)

    # right: SlaveReqM[s], rows = slaves, columns = masters
    x1, y1 = 18.0, 3.6
    text(d, (x1 + W / 2, y1 + 2.0), "SlaveReqM[s]", fontsize=13, color=RED)
    for i, m in enumerate("DI"):
        text(d, (x1 + i * W, y1 + 0.95), m, fontsize=10, color=GREY)
    req = {"IMEM": [0, 1], "DMEM": [0, 0], "UART": [0, 0], "Timer": [0, 0], "GPIO": [1, 0]}
    for r, (s, bits) in enumerate(req.items()):
        y = y1 - r * H * 1.2
        text(d, (x1 - 1.0, y), f"s = {s}", fontsize=11, halign="right")
        for i, b in enumerate(bits):
            cell(d, x1 + i * W, y, b)

    # arrow between the matrices
    arrow(d, (11.0, 1.2), (14.2, 1.2), color=GREY)
    text(d, (12.6, 1.85), "transpose", fontsize=11, color=GREY)
    text(d, (12.6, 0.45), "& MReq, & ~DecErr", fontsize=9, color=GREY)
    text(d, (10.5, -3.2),
         "D stores to GPIO, I fetches from IMEM: no contention, so GrantM[s] = SlaveReqM[s]",
         fontsize=10, color=GREY)
    return d
