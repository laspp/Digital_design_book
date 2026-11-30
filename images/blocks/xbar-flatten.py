"""Flattened crossbar master ports: each vector is the concatenation of one
slice per master. Master m owns bit m of MReq, bits [m*4 +: 4] of MBe and
bits [m*32 +: 32] of MAddr. MASTER_D = 0 sits at the low end, MASTER_I = 1
above it."""
from schemdraw import flow
from _boxes import new, text, GREY, INK, RED, RED_FILL
from _style import block

H = 1.3
X0 = 4.0          # left edge of every vector (MSB side)

# name, slice width, msb/lsb of the I and D slices, signals, part selects
ROWS = [
    ("MAddr", 6.0, ("63", "32"), ("31", "0"),
     ("ObiIAddr", "[MASTER_I*32 +: 32]"), ("ObiDAddr", "[MASTER_D*32 +: 32]")),
    ("MBe", 3.6, ("7", "4"), ("3", "0"),
     ("4'b1111", "[MASTER_I*4 +: 4]"), ("ObiDBe", "[MASTER_D*4 +: 4]")),
    ("MReq", 3.0, ("1", ""), ("0", ""),
     ("ObiIReq", "[MASTER_I]"), ("ObiDReq", "[MASTER_D]")),
]


def seg(d, x, y, w, hot, sig, sel, msb, lsb):
    el = flow.Box(w=w, h=H).at((x + w / 2, y)).anchor("center")
    el = block(el, fill=RED_FILL, edge=RED) if hot else block(el)
    d.add(el)
    small = w < 3.2
    text(d, (x + w / 2, y + 0.22), sig, fontsize=10 if small else 11,
         color=RED if hot else INK)
    text(d, (x + w / 2, y - 0.3), sel, fontsize=8 if small else 9, color=GREY)
    text(d, (x + 0.25, y + H / 2 + 0.3), msb, fontsize=9, color=GREY, halign="left")
    if lsb:
        text(d, (x + w - 0.25, y + H / 2 + 0.3), lsb, fontsize=9, color=GREY,
             halign="right")


def draw():
    d = new()
    for r, (name, w, ib, db, isig, dsig) in enumerate(ROWS):
        y = -r * 2.6
        text(d, (X0 - 0.4, y), name, fontsize=12, halign="right")
        seg(d, X0, y, w, True, *isig, *ib)
        seg(d, X0 + w, y, w, False, *dsig, *db)
    text(d, (X0 + 3.0, 2.0), "master I = 1", fontsize=12, color=RED)
    text(d, (X0 + 9.0, 2.0), "master D = 0", fontsize=12, color=INK)
    text(d, (X0 + 6.0, -6.7),
         "one vector per signal, one slice per master: master m owns [m*W +: W]",
         fontsize=10, color=GREY)
    return d
