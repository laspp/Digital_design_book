"""OBI: a manager and a subordinate connected by two channels, each with its
own handshake. Channel A carries the request (req/gnt), channel R the
response (rvalid/rready)."""
from _boxes import new, box, text, arrow, line, GREY, INK, RED


def draw():
    d = new()
    box(d, 0, -0.7, 4.2, 9.6, "Manager\n(CPU)", hot=True)
    box(d, 16, -0.7, 4.2, 9.6, "Subordinate\n(memory,\nperipheral)")
    x0, x1 = 2.1, 13.9
    # channel A, top: manager to subordinate
    text(d, (8, 3.9), "Address channel A", color=RED, fontsize=12)
    for y, name, fwd in ((2.5, "addr, we, be, wdata", True), (1.5, "req", True), (0.5, "gnt", False)):
        arrow(d, (x0, y) if fwd else (x1, y), (x1, y) if fwd else (x0, y), color=RED)
        text(d, (8, y + 0.35), name, fontsize=11)
    # channel R, bottom: subordinate to manager
    text(d, (8, -0.9), "Response channel R", color=INK, fontsize=12)
    for y, name, fwd in ((-2.0, "rvalid", False), (-3.0, "rdata, err", False), (-4.0, "rready", True)):
        arrow(d, (x0, y) if fwd else (x1, y), (x1, y) if fwd else (x0, y))
        text(d, (8, y + 0.35), name, fontsize=11)
    return d
