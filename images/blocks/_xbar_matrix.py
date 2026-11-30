"""Crossbar matrix annotated with the signals of obi_xbar for one cycle.
A crosspoint is filled (connected) when GrantM[s][m] and SReq[s] are both 1,
a dashed ring when master m requests slave s but is not connected (lost the
arbitration, or the slave is busy), and a small grey ring otherwise.
Vectors are written as strings, most significant bit first."""
from schemdraw import elements as elm
from _boxes import new, text, line, GREY, INK, RED

SLAVES = ["IMEM", "DMEM", "UART", "Timer", "GPIO"]
MASTERS = ["D", "I"]                  # master index 0 = D, 1 = I
YM = {"D": 2.0, "I": 0.0}
X0, DX = 6.0, 2.2
Y_TOP, Y_BOT = 3.7, -1.3


def bit(vec, i):
    """Bit i (0 = rightmost) of a vector string."""
    return vec[len(vec) - 1 - i] == "1"


def matrix(title, mreq, sel, req, grant, sreq, decerr=None, note=None):
    """mreq {m: 0/1}, sel {m: '10000'}, req/grant {slave: '01'},
    sreq {slave: 0/1}, decerr {m: 0/1}."""
    d = new()
    xs = [X0 + j * DX for j in range(5)]
    text(d, (X0 + 4 * DX / 2, Y_TOP + 1.9), title, fontsize=12)
    for x, n in zip(xs, SLAVES):
        line(d, (x, Y_TOP), (x, Y_BOT), color=GREY)
        text(d, (x, Y_TOP + 0.6), n, fontsize=10)
    for m, y in YM.items():
        line(d, (X0 - 1.0, y), (xs[-1] + 0.9, y), color=GREY)
        text(d, (X0 - 1.4, y + 0.25), m, fontsize=12, halign="right")
        text(d, (X0 - 1.4, y - 0.45), f"MReq = {mreq[m]}", fontsize=9, halign="right",
             color=RED if mreq[m] else GREY)
        text(d, (xs[-1] + 1.3, y + 0.25), f"SlaveSel[{m}] = 5'b{sel[m]}", fontsize=10, halign="left",
             color=RED if "1" in sel[m] else INK)
        if decerr and decerr.get(m):
            text(d, (xs[-1] + 1.3, y - 0.45), "DecErr = 1: error responder", fontsize=9,
                 halign="left", color=RED)
    # crosspoint states
    state = {}
    for mi, m in enumerate(MASTERS):
        for j, s in enumerate(SLAVES):
            g = bit(grant[s], mi)
            r = bit(req[s], mi)
            if g and sreq[s]:
                state[(m, j)] = "on"
            elif r:
                state[(m, j)] = "wait"
            else:
                state[(m, j)] = "off"
    for (m, j), st in state.items():
        if st == "on":
            x, y = xs[j], YM[m]
            line(d, (X0 - 1.0, y), (x, y), color=RED)
            line(d, (x, y), (x, Y_TOP), color=RED)
    for (m, j), st in state.items():
        x, y = xs[j], YM[m]
        if st == "on":
            d.add(elm.Dot(radius=0.2).at((x, y)).color(RED))
        elif st == "wait":
            d.add(elm.Dot(radius=0.2, open=True).at((x, y)).color(RED).linestyle("--"))
        else:
            d.add(elm.Dot(radius=0.12, open=True).at((x, y)).color(GREY))
    # signal rows under the matrix
    rows = [("SlaveReqM[s]", {s: req[s] for s in SLAVES}),
            ("GrantM[s]", {s: grant[s] for s in SLAVES}),
            ("SReq[s]", {s: str(sreq[s]) for s in SLAVES})]
    for k, (name, vals) in enumerate(rows):
        y = Y_BOT - 0.9 - k * 0.85
        text(d, (X0 - 1.0, y), name, fontsize=10, halign="right")
        for x, s in zip(xs, SLAVES):
            v = vals[s]
            text(d, (x, y), v, fontsize=10, color=RED if "1" in v else GREY)
    if note:
        text(d, (X0 + 2 * DX, Y_BOT - 0.9 - 3 * 0.85 - 0.2), note, fontsize=9, color=GREY)
    return d
