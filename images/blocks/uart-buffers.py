"""How the two one-word buffers of the UART (interface_circuit in HIPV-SoC
rtl/periph/uart_system.sv, instantiated in uart.sv) connect the bus side to
the transmitter and the receiver. Each buffer is a data register and a flag.
The producer fills it (loads the data, sets the flag), the consumer empties
it (clears the flag), and the flag goes to STATUS. The buffers sit on the
boundary between the bus side and the slow serial side."""
from schemdraw import elements as elm
from _boxes import new, box, text, arrow, line, GREY, INK, RED


def buffer(d, y, name):
    """Outer box with a data register on top and a flag below it."""
    box(d, 7.0, y, 5.0, 3.8, "")
    text(d, (7.0, y + 2.3), name, fontsize=10)
    box(d, 7.0, y + 0.9, 4.0, 1.1, "data (one_word_buffer)", size=9)
    box(d, 7.0, y - 0.9, 4.0, 1.1, "flag: 1 = full", hot=True, size=9)


def draw():
    d = new()
    # boundary between the bus side and the serial side
    for a, b in [(12.6, 9.8), (4.0, 1.6), (-4.0, -5.0)]:
        d.add(elm.Line().at((7.0, a)).to((7.0, b)).color(GREY).linestyle("--"))
    text(d, (1.5, 12.9), "bus side: one cycle per access", fontsize=10, color=GREY)
    text(d, (13.5, 12.9), "serial side: about 26 000 cycles per frame",
         fontsize=10, color=GREY)

    # ---------------- transmit direction ----------------
    ty = 7.0
    buffer(d, ty, "TX buffer")
    text(d, (7.0, ty - 2.6), "filled by the bus, emptied by the transmitter",
         fontsize=8, color=GREY)
    # bus side inputs and the flag output
    arrow(d, (-3.0, ty + 0.9), (5.0, ty + 0.9))
    text(d, (-3.2, ty + 0.9), "ObiWdata", fontsize=10, halign="right")
    arrow(d, (-3.0, ty - 0.6), (5.0, ty - 0.6))
    text(d, (-3.2, ty - 0.6), "WrTx: fill", fontsize=10, halign="right")
    arrow(d, (5.0, ty - 1.2), (-3.0, ty - 1.2), color=RED)
    text(d, (-3.2, ty - 1.2), "TxEmpty: STATUS[0]", fontsize=10,
         halign="right", color=RED)
    # data to the transmitter
    box(d, 15.0, ty, 4.0, 3.0, "uarttx", size=11)
    arrow(d, (9.0, ty + 0.9), (13.0, ty + 0.9))
    text(d, (11.0, ty + 1.25), "TxData[7:0]", fontsize=9)
    arrow(d, (17.0, ty), (20.5, ty))
    text(d, (20.7, ty), "Tx", fontsize=12, halign="left")
    # start, one cycle after the write
    arrow(d, (-3.0, 10.6), (-0.4, 10.6))
    text(d, (-3.2, 10.6), "WrTx", fontsize=10, halign="right")
    box(d, 1.0, 10.6, 2.8, 1.1, "txstartreg", size=9)
    line(d, (2.4, 10.6), (15.0, 10.6))
    arrow(d, (15.0, 10.6), (15.0, ty + 1.5))
    text(d, (11.0, 10.9), "Start = TxStartQ", fontsize=9)
    # the transmitter empties the buffer at the end of the frame
    arrow(d, (13.0, ty - 0.9), (9.0, ty - 0.9), color=RED)
    text(d, (12.0, ty - 0.55), "TxDone: empty", fontsize=9, color=RED)

    # ---------------- receive direction ----------------
    ry = -1.0
    buffer(d, ry, "RX buffer")
    text(d, (7.0, ry - 2.6), "filled by the receiver, emptied by the bus",
         fontsize=8, color=GREY)
    box(d, 15.0, ry, 4.0, 3.0, "uartrx", size=11)
    arrow(d, (20.5, ry), (17.0, ry))
    text(d, (20.7, ry), "Rx", fontsize=12, halign="left")
    arrow(d, (13.0, ry + 0.9), (9.0, ry + 0.9))
    text(d, (11.0, ry + 1.25), "RxByte", fontsize=9)
    arrow(d, (13.0, ry - 0.9), (9.0, ry - 0.9), color=RED)
    text(d, (11.0, ry - 0.55), "RxDone: fill", fontsize=9, color=RED)
    # bus side: data to the read mux, pop, flag
    arrow(d, (5.0, ry + 0.9), (-3.0, ry + 0.9))
    text(d, (-3.2, ry + 0.9), "RxData: read mux", fontsize=10, halign="right")
    arrow(d, (-3.0, ry - 0.6), (5.0, ry - 0.6))
    text(d, (-3.2, ry - 0.6), "RdRx: empty", fontsize=10, halign="right")
    arrow(d, (5.0, ry - 1.2), (-3.0, ry - 1.2), color=RED)
    text(d, (-3.2, ry - 1.2), "~RxEmpty: STATUS[1]", fontsize=10,
         halign="right", color=RED)

    # Speed drives the bit period of both engines
    box(d, 15.0, 3.0, 3.2, 1.1, "Speed", size=9)
    arrow(d, (15.6, 3.55), (15.6, ty - 1.5))
    arrow(d, (15.6, 2.45), (15.6, ry + 1.5))
    text(d, (15.9, 4.4), "Limit", fontsize=8, color=GREY, halign="left")
    return d
