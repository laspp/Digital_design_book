"""The three synchronous RAM primitives of HIPV-SoC rtl/mem: single-port
(one read/write port), simple dual-port (one write port, one read port) and
true dual-port (two independent read/write ports). Every read is
synchronous: the data appears one clock cycle after the address."""
from _boxes import new, box, text, arrow, line, GREY, INK, RED


def ram(d, x, title, sub, left, right, hot=False):
    box(d, x, 0.0, 3.6, 5.2, "", hot=hot)
    text(d, (x, 0.3), title, fontsize=11, color=RED if hot else INK)
    text(d, (x, -0.3), "mem[]", fontsize=9, color=GREY)
    text(d, (x, -3.4), sub, fontsize=10)
    for i, s in enumerate(left):
        y = 1.8 - i * 1.2
        if s.startswith("dataout"):
            arrow(d, (x - 1.8, y), (x - 4.0, y))
        else:
            arrow(d, (x - 4.0, y), (x - 1.8, y))
        text(d, (x - 4.1, y), s, fontsize=10, halign="right")
    for i, (s, out) in enumerate(right):
        y = 1.8 - i * 1.2
        if out:
            arrow(d, (x + 1.8, y), (x + 4.0, y))
        else:
            arrow(d, (x + 4.0, y), (x + 1.8, y))
        text(d, (x + 4.1, y), s, fontsize=10, halign="left")


def draw():
    d = new()
    ram(d, 0.0, "single-port", "1 R/W port",
        ["addr_a", "datain_a", "we_a"], [("dataout_a", True)])
    ram(d, 13.5, "simple", "1 W + 1 R port",
        ["addr_w", "datain", "we"], [("addr_r", False), ("dataout", True)])
    ram(d, 27.0, "true dual-port", "2 R/W ports (used in HIPV)",
        ["addr_a", "datain_a", "we_a", "dataout_a"],
        [("addr_b", False), ("datain_b", False), ("we_b", False), ("dataout_b", True)],
        hot=True)
    return d
