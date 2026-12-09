"""The UART peripheral (HIPV-SoC rtl/periph/uart.sv): two one-word buffers
(interface_circuit) decouple the bus from the serial engine. A write of TX
loads the TX buffer and, one cycle later, starts the transmitter. The
receiver loads the RX buffer, and a read of RX empties it. SPEED sets the
bit period of both directions. The OBI slave interface is the same as in the
GPIO."""
from _boxes import new, box, text, arrow, line, GREY, INK, RED
from schemdraw import elements as elm


def draw():
    d = new()
    # ---- transmit path (top) ----
    arrow(d, (-1.0, 7.0), (2.0, 7.0))
    text(d, (-1.2, 7.3), "ObiWdata,", fontsize=10, halign="right")
    text(d, (-1.2, 6.7), "WrTx", fontsize=10, halign="right")
    box(d, 4.5, 7.0, 5.0, 2.0, "", size=10)
    text(d, (4.5, 7.35), "TX buffer", fontsize=10)
    text(d, (4.5, 6.75), "interface_circuit", fontsize=8, color=GREY)
    arrow(d, (7.0, 7.0), (11.0, 7.0))
    text(d, (9.0, 7.3), "TxData[7:0]", fontsize=9)
    box(d, 13.0, 7.0, 4.0, 2.4, "uarttx", hot=True, size=11)
    arrow(d, (15.0, 7.0), (19.0, 7.0), color=RED)
    text(d, (19.2, 7.0), "Tx", fontsize=12, halign="left", color=RED)
    # tx_start delayed by one cycle
    arrow(d, (-1.0, 9.6), (2.4, 9.6))
    text(d, (-1.2, 9.6), "WrTx", fontsize=10, halign="right")
    box(d, 4.0, 9.6, 3.2, 1.2, "txstartreg", size=9)
    line(d, (5.6, 9.6), (12.0, 9.6)); arrow(d, (12.0, 9.6), (12.0, 8.2))
    text(d, (9.0, 9.9), "TxStartQ (one cycle later)", fontsize=9, color=RED)
    # TxDone empties the TX buffer
    line(d, (13.0, 5.8), (13.0, 5.2)); line(d, (13.0, 5.2), (4.5, 5.2))
    arrow(d, (4.5, 5.2), (4.5, 6.0))
    text(d, (9.0, 4.9), "TxDone: read_req", fontsize=9, color=GREY)

    # SPEED register to both directions
    box(d, 13.0, 3.2, 3.6, 1.4, "Speed", size=10)
    arrow(d, (13.0, 3.9), (13.0, 5.8 - 0.0)) if False else None
    line(d, (14.8, 3.2), (16.6, 3.2))
    line(d, (16.6, 3.2), (16.6, 5.4)); arrow(d, (16.6, 5.4), (14.6, 5.8))
    line(d, (16.6, 3.2), (16.6, 1.0)); arrow(d, (16.6, 1.0), (14.6, 0.6))
    text(d, (16.8, 3.2), "Limit", fontsize=9, halign="left")

    # ---- receive path (bottom) ----
    arrow(d, (19.0, -0.6), (15.0, -0.6))
    text(d, (19.2, -0.6), "Rx", fontsize=12, halign="left")
    box(d, 13.0, -0.6, 4.0, 2.4, "uartrx", hot=True, size=11)
    arrow(d, (11.0, -0.6), (7.0, -0.6))
    text(d, (9.0, -0.3), "RxByte, RxDone", fontsize=9)
    box(d, 4.5, -0.6, 5.0, 2.0, "", size=10)
    text(d, (4.5, -0.25), "RX buffer", fontsize=10)
    text(d, (4.5, -0.85), "interface_circuit", fontsize=8, color=GREY)
    arrow(d, (2.0, -0.6), (-1.0, -0.6))
    text(d, (-1.2, -0.6), "RxData", fontsize=10, halign="right")
    arrow(d, (-1.0, -2.6), (4.5, -2.6)); arrow(d, (4.5, -2.6), (4.5, -1.6))
    text(d, (-1.2, -2.6), "RdRx (pop)", fontsize=10, halign="right")

    # status
    text(d, (4.5, 2.6), "STATUS = {~RxEmpty, TxEmpty}", fontsize=10, color=RED)
    arrow(d, (4.5, 5.95), (4.5, 3.1), color=RED) if False else None
    return d
