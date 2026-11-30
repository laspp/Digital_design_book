"""The crossbar as a matrix: a horizontal wire for each master, a vertical
wire for each slave, and a crosspoint at every intersection. A filled
crosspoint connects a master to a slave. Left: no contention, both masters
connected at once. Right: both want the DMEM, so only the winner is
connected and the other waits."""
from schemdraw import elements as elm
from _boxes import new, text, line, GREY, INK, RED

SLAVES = ["IMEM", "DMEM", "UART", "Timer", "GPIO"]
YM = {"D": 2.0, "I": 0.0}     # master wires
DX = 2.0                      # slave wire pitch
Y_TOP, Y_BOT = 3.6, -1.4


def panel(d, x0, title, active, waiting=()):
    text(d, (x0 + 6.0, Y_TOP + 1.6), title, fontsize=12, color=INK)
    xs = [x0 + 2.2 + j * DX for j in range(5)]
    # slave wires and names
    for x, n in zip(xs, SLAVES):
        line(d, (x, Y_TOP), (x, Y_BOT), color=GREY)
        text(d, (x, Y_TOP + 0.55), n, fontsize=10)
    # master wires and names
    for m, y in YM.items():
        line(d, (x0, y), (xs[-1] + 0.9, y), color=GREY)
        text(d, (x0 - 0.5, y), m, fontsize=12, halign="right")
    # active paths first, then crosspoints on top
    for m, j in active:
        x, y = xs[j], YM[m]
        line(d, (x0, y), (x, y), color=RED)
        line(d, (x, y), (x, Y_TOP), color=RED)
    for m, y in YM.items():
        for j, x in enumerate(xs):
            if (m, j) in active:
                d.add(elm.Dot(radius=0.2).at((x, y)).color(RED))
            elif (m, j) in waiting:
                d.add(elm.Dot(radius=0.2, open=True).at((x, y)).color(RED).linestyle("--"))
            else:
                d.add(elm.Dot(radius=0.12, open=True).at((x, y)).color(GREY))


def draw():
    d = new()
    panel(d, 0.0, "Different slaves", active={("D", 4), ("I", 0)})
    text(d, (6.0, Y_BOT - 0.9), "D stores to GPIO, I fetches from IMEM:\nboth connected, same cycle",
         fontsize=10, color=GREY)
    panel(d, 15.0, "Same slave", active={("D", 1)}, waiting={("I", 1)})
    text(d, (21.0, Y_BOT - 0.9), "D and I both want DMEM:\nD connected, I waits for the next round",
         fontsize=10, color=GREY)
    return d
