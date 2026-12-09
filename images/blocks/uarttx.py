"""Inside uarttx (HIPV-SoC rtl/periph/uarttx.sv): the baud rate generator
gives one Tick per bit period, the shift register presents the byte LSB
first, and the control FSM sequences the frame and drives Tx."""
from _boxes import new, box, text, arrow, line, GREY, INK, RED


def draw():
    d = new()
    box(d, 3.0, 5.0, 3.6, 1.8, "baudgen", size=11)
    arrow(d, (-1.0, 5.0), (1.2, 5.0))
    text(d, (-1.2, 5.0), "Limit", fontsize=10, halign="right")
    box(d, 3.0, 1.0, 3.6, 1.8, "shiftreg", size=11)
    arrow(d, (-1.0, 1.0), (1.2, 1.0))
    text(d, (-1.2, 1.0), "Data", fontsize=10, halign="right")
    box(d, 11.0, 3.0, 4.4, 5.6, "uarttxctrl", hot=True, size=11)
    text(d, (11.0, 1.6), "IDLE, START,", fontsize=9, color=RED)
    text(d, (11.0, 1.1), "DATA, STOP", fontsize=9, color=RED)
    arrow(d, (4.8, 5.4), (8.8, 5.4))
    text(d, (6.8, 5.7), "Tick", fontsize=9)
    arrow(d, (8.8, 4.6), (4.8, 4.6))
    text(d, (6.8, 4.25), "BaudClear", fontsize=9)
    arrow(d, (4.8, 1.4), (8.8, 1.4))
    text(d, (6.8, 1.7), "SerialBit", fontsize=9)
    arrow(d, (8.8, 0.6), (4.8, 0.6))
    text(d, (6.8, 0.25), "Load, Shift", fontsize=9)
    arrow(d, (8.0, 7.2), (8.8, 5.9)) if False else None
    arrow(d, (11.0, 7.4), (11.0, 5.8))
    text(d, (11.0, 7.7), "Start", fontsize=10)
    arrow(d, (13.2, 4.0), (16.0, 4.0), color=RED)
    text(d, (16.2, 4.0), "Tx", fontsize=11, halign="left", color=RED)
    arrow(d, (13.2, 2.0), (16.0, 2.0))
    text(d, (16.2, 2.0), "Busy, Done", fontsize=10, halign="left")
    return d
