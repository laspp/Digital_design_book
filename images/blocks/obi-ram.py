"""The unified memory of HIPV (HIPV-SoC rtl/mem/obi_ram.sv): one true
dual-port RAM behind two OBI slave ports. Port A serves the IMEM window,
port B the DMEM window, and both windows see the same physical words."""
from _boxes import new, box, text, arrow, line, GREY, INK, RED


def draw():
    d = new()
    # dashed outline of obi_ram
    from schemdraw import elements as elm
    x0, y0, x1, y1 = 3.6, 5.4, 22.4, -3.4
    for a, b in [((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)),
                 ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))]:
        d.add(elm.Line().at(a).to(b).color(GREY).linestyle("--"))
    text(d, (13.0, 5.9), "obi_ram", fontsize=10, color=GREY)

    for y, win, port, sl in [(3.0, "IMEM window", "A", "SLAVE_IMEM"),
                             (-1.0, "DMEM window", "B", "SLAVE_DMEM")]:
        arrow(d, (-1.0, y + 0.3), (5.0, y + 0.3))
        arrow(d, (5.0, y - 0.3), (-1.0, y - 0.3))
        text(d, (-1.2, y + 0.3), win, fontsize=10, halign="right")
        text(d, (-1.2, y - 0.3), f"crossbar slave {sl}", fontsize=8,
             color=GREY, halign="right")
        text(d, (2.2, y + 0.65), f"OBI port {port}", fontsize=8, color=GREY)
        box(d, 8.0, y, 6.0, 2.2, "", size=10)
        text(d, (8.0, y + 0.3), f"port{port.lower()}", fontsize=10)
        text(d, (8.0, y - 0.35), "obi_ram_port", fontsize=8, color=GREY)
        arrow(d, (11.0, y + 0.3), (15.5, y + 0.3))
        arrow(d, (15.5, y - 0.3), (11.0, y - 0.3))
        text(d, (13.0, y + 0.65), f"RAM port {port}", fontsize=8, color=GREY)
    box(d, 18.0, 1.0, 5.0, 7.0, "", hot=True)
    text(d, (18.0, 1.6), "sync_dual_port_RAM", fontsize=10, color=RED)
    text(d, (18.0, 0.9), "2^14 words x 32 bits", fontsize=9)
    text(d, (18.0, 0.3), "INIT_FILE image", fontsize=9, color=GREY)
    return d
