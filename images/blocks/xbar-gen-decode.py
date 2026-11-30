"""The decoders of obi_xbar after elaboration: the generate for loop over m
(label gen_decode) creates one obi_decoder per master, gen_decode[0].dec and
gen_decode[1].dec. Each copy takes its slice of the flattened MAddr and drives
element m of SlaveSel and bit m of DecErr. Example: master D stores to the
GPIO, master I fetches from the IMEM."""
from schemdraw import elements as elm, flow
from _boxes import new, box, text, arrow, GREY, INK, RED, RED_FILL
from _style import block

CW, CH = 0.9, 0.8          # one bit cell of SlaveSel / DecErr
SLAVES = ["GPIO", "Timer", "UART", "DMEM", "IMEM"]   # bit 4 ... bit 0

# m, master name, address, SlaveSel bits (bit 4 first)
MASTERS = [(0, "D", "0x2000_2008", [1, 0, 0, 0, 0]),
           (1, "I", "0x0000_0040", [0, 0, 0, 0, 1])]


def cell(d, x, y, bit):
    el = flow.Box(w=CW, h=CH).at((x, y)).anchor("center")
    el = block(el, fill=RED_FILL, edge=RED) if bit else block(el)
    d.add(el)
    text(d, (x, y), str(bit), fontsize=11, color=RED if bit else INK)


def dashed(d, x0, y0, x1, y1):
    for a, b in [((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)),
                 ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))]:
        d.add(elm.Line().at(a).to(b).color(GREY).linestyle("--"))


def draw():
    d = new()
    # the generate block
    dashed(d, 5.2, 4.6, 10.8, -4.4)
    text(d, (8.0, 5.1), "generate for (m = 0; m < NUM_MASTERS; m++) : gen_decode",
         fontsize=10, color=GREY)
    # slave names above the first SlaveSel row
    x0 = 13.2
    for j, n in enumerate(SLAVES):
        text(d, (x0 + j * CW, 3.85), n, fontsize=8, color=GREY)

    for m, name, addr, bits in MASTERS:
        y = 2.0 - m * 4.4
        # slice of the flattened address vector
        box(d, 1.0, y, 4.4, 1.6, "", size=10)
        text(d, (1.0, y + 0.3), f"MAddr[{m}*32 +: 32]", fontsize=10)
        text(d, (1.0, y - 0.35), f"{addr}  (master {name})", fontsize=9, color=GREY)
        arrow(d, (3.2, y), (5.8, y))
        # the generated decoder
        box(d, 8.0, y, 4.4, 2.2, "")
        text(d, (8.0, y + 0.35), f"gen_decode[{m}].dec", fontsize=11)
        text(d, (8.0, y - 0.4), "obi_decoder", fontsize=9, color=GREY)
        # outputs: element m of SlaveSel, bit m of DecErr
        ys, ye = y + 0.55, y - 0.6
        arrow(d, (10.2, ys), (x0 - CW / 2, ys))
        arrow(d, (10.2, ye), (x0 - CW / 2, ye))
        for j, b in enumerate(bits):
            cell(d, x0 + j * CW, ys, b)
        cell(d, x0, ye, 0)
        text(d, (x0 + 4 * CW + 0.8, ys), f"SlaveSel[{m}]", fontsize=11, halign="left")
        text(d, (x0 + 0.8, ye), f"DecErr[{m}]", fontsize=11, halign="left")

    text(d, (8.0, -5.4),
         "one copy per value of m: a slice of the flattened MAddr in, element m of the arrays out",
         fontsize=10, color=GREY)
    return d
