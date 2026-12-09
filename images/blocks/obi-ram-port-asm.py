"""ASM chart of obi_ram_port (HIPV-SoC rtl/mem/obi_ram_port.sv). IDLE grants
every request. A read or a full-word write uses the RAM at once and goes to
RESP. A sub-word write reads the old word in IDLE and writes the merged word
in RMW. RESP returns the response, which the fabric always accepts."""
from schemdraw import flow
from schemdraw import elements as elm
from schemdraw.backends import svg, svgtext
from _style import new_drawing, block, line, GREY

_t = svgtext.text_approx_size


def _amp(text, *a, **kw):
    return _t(text.replace("&", "8"), *a, **kw)


svgtext.text_approx_size = svg.text_approx_size = _amp


def arrow(d, *pts):
    if len(pts) > 2:
        line(d, *pts[:-1])
    d.add(elm.Arrow().at(pts[-2]).to(pts[-1]))


def sbox(d, xy, name, body, w=5.6, h=1.6):
    return d.add(block(flow.Box(w=w, h=h)).at(xy).anchor("N")
                 .label(f"$\\bf{{{name}}}$\n{body}"))


def dec(d, xy, text, w=3.6, **exits):
    return d.add(block(flow.Decision(w=w, h=1.4, **exits), fill="white")
                 .at(xy).anchor("center").label(text))


def cond(d, xy, text, w=4.6, h=0.9):
    return d.add(block(flow.RoundBox(w=w, h=h)).at(xy).anchor("center").label(text))


def draw():
    d = new_drawing(fontsize=11)
    x = 0.0
    st = sbox(d, (x, 0.0), "IDLE", "ObiGnt = 1\nRamAddr = live ObiAddr", h=1.9)
    g = dec(d, (x, -3.2), "ObiReq", W="0", S="1")
    arrow(d, st.S, g.N)
    line(d, g.W, (x - 4.6, -3.2), (x - 4.6, 0.6))
    arrow(d, (x - 4.6, 0.6), (x, 0.6))
    c0 = cond(d, (x, -5.2), "capture Addr, Wdata, Be")
    arrow(d, g.S, c0.N)
    w = dec(d, (x, -7.3), "sub-word\nwrite?", w=3.6, E="1", S="0")
    arrow(d, c0.S, w.N)
    # 0 branch: read or full-word write
    c1 = cond(d, (x, -9.4), "RamWe = ObiWe")
    arrow(d, w.S, c1.N)
    line(d, c1.S, (x, -10.6), (x + 13.0, -10.6))
    arrow(d, (x + 13.0, -10.6), (x + 13.0, -11.4))
    # 1 branch: read old word, then RMW
    line(d, w.E, (x + 6.0, -7.3))
    arrow(d, (x + 6.0, -7.3), (x + 6.0, -7.6))
    rmw = sbox(d, (x + 6.0, -7.6), "RMW",
               "RamAddr = AddrQ, RamWe = 1\nRamWdata = merge", w=6.2, h=1.9)
    line(d, rmw.S, (x + 6.0, -10.6))
    d.add(elm.Dot().at((x + 6.0, -10.6)))
    # RESP
    rs = sbox(d, (x + 13.0, -11.4), "RESP", "ObiRvalid = 1\nObiRdata = RamRdata",
              h=1.9)
    line(d, rs.S, (x + 13.0, -14.0), (x - 5.6, -14.0), (x - 5.6, 1.4),
         (x, 1.4))
    d.add(elm.Arrow().at((x, 1.4)).to((x, 0.0)))
    d.add(elm.Label().at((x + 8.0, -13.7)).label("response always accepted",
          fontsize=9, color=GREY))
    d.add(elm.Arrow().at((x, 2.6)).to((x, 1.4)))
    d.add(elm.Label().at((x, 2.9)).label("reset"))
    d.add(elm.Dot().at((x, 1.4)))
    d.add(elm.Label().at((x - 2.6, -9.4)).label("read: RAM reads\nsw: RAM writes",
          fontsize=9, color=GREY, halign="right"))
    return d
