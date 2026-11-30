"""Four arbitration schemes on the same requests: masters 1 and 2 request,
master 0 is idle. Fixed priority grants master 1, round robin with the pointer
at master 2 grants master 2, weighted round robin skips the idle slots of
master 0 and grants master 1, time division wastes the slot of master 0."""
from schemdraw import elements as elm, flow
from _boxes import new, text, arrow, line, GREY, INK, RED, RED_FILL, FILL
from _style import block

W, H = 1.8, 1.1
REQ = {0: False, 1: True, 2: True}


def slot(d, x, y, m, win=False, label=None):
    """A box for master m: red if it wins, dashed if it is idle."""
    el = flow.Box(w=W, h=H).at((x, y)).anchor("center")
    if win:
        el = block(el, fill=RED_FILL, edge=RED)
    else:
        el = block(el)
        if not REQ[m]:
            el = el.linestyle("--").fill("#FFFFFF")
    d.add(el)
    col = RED if win else (INK if REQ[m] else GREY)
    text(d, (x, y), label or f"M{m}", fontsize=11, color=col)


def loop(d, x0, x1, y):
    """Return arrow under a row of slots, from the last back to the first."""
    yb = y - H / 2 - 0.6
    line(d, (x1, y - H / 2), (x1, yb), color=GREY)
    line(d, (x1, yb), (x0, yb), color=GREY)
    arrow(d, (x0, yb), (x0, y - H / 2), color=GREY)


def marker(d, x, y, s):
    arrow(d, (x, y + H / 2 + 0.9), (x, y + H / 2 + 0.05), color=RED)
    text(d, (x, y + H / 2 + 1.25), s, fontsize=9, color=RED)
    # reset schemdraw's direction state so later labels sit centred
    d.add(elm.Line().at((x, y)).right().length(0.001).color("#FFFFFF"))


def title(d, x, y, s):
    text(d, (x, y), s, fontsize=13, color=RED, halign="left")


def note(d, x, y, s):
    text(d, (x, y), s, fontsize=9, color=GREY, halign="left")


def draw():
    d = new()
    # --- fixed priority ---
    x, y = 0.0, 0.0
    title(d, x, y + 2.6, "Fixed priority")
    for i, m in enumerate([0, 1, 2]):
        slot(d, x + 1.0 + i * 3.0, y, m, win=(m == 1))
        if i < 2:
            text(d, (x + 2.5 + i * 3.0, y), ">", fontsize=14, color=GREY)
    note(d, x, y - 1.6, "the order never changes:")
    note(d, x, y - 2.2, "the lowest requesting index wins")

    # --- round robin ---
    x = 12.0
    title(d, x, y + 2.6, "Round robin")
    for i, m in enumerate([0, 1, 2]):
        slot(d, x + 1.0 + i * 2.4, y, m, win=(m == 2))
        if i < 2:
            arrow(d, (x + 1.9 + i * 2.4, y), (x + 2.5 + i * 2.4, y), color=GREY)
    loop(d, x + 1.0, x + 5.8, y)
    marker(d, x + 5.8, y, "Ptr")
    note(d, x + 7.4, y + 0.3, "search starts at Ptr")
    note(d, x + 7.4, y - 0.3, "and wraps around,")
    note(d, x + 7.4, y - 0.9, "then Ptr moves past")
    note(d, x + 7.4, y - 1.5, "the winner")

    # --- weighted round robin ---
    x, y = 0.0, -7.0
    title(d, x, y + 2.6, "Weighted round robin")
    seq = [0, 0, 1, 2]
    for i, m in enumerate(seq):
        slot(d, x + 1.0 + i * 2.4, y, m, win=(i == 2))
        if i < 3:
            arrow(d, (x + 1.9 + i * 2.4, y), (x + 2.5 + i * 2.4, y), color=GREY)
    loop(d, x + 1.0, x + 8.2, y)
    marker(d, x + 1.0, y, "next")
    note(d, x, y - 2.4, "M0 owns two turns per round,")
    note(d, x, y - 3.0, "turns of an idle master are skipped")

    # --- time division ---
    x = 12.0
    title(d, x, y + 2.6, "Time division (TDMA)")
    seq = [0, 1, 2, 0]
    for i, m in enumerate(seq):
        slot(d, x + 1.0 + i * 2.4, y, m, label=f"t{i}: M{m}")
        if i < 3:
            arrow(d, (x + 1.9 + i * 2.4, y), (x + 2.5 + i * 2.4, y), color=GREY)
    loop(d, x + 1.0, x + 8.2, y)
    marker(d, x + 1.0, y, "now")
    note(d, x, y - 2.4, "every slot has a fixed owner: the slot of idle M0")
    note(d, x, y - 3.0, "is wasted while M1 and M2 wait")

    text(d, (12.0, -12.0),
         "same requests in every scheme: M1 and M2 request, M0 is idle (dashed), red wins",
         fontsize=10, color=GREY)
    return d
