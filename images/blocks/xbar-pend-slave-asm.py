"""ASM chart of the pending slave register of one master (gen_response[m] in
HIPV-SoC rtl/interconnect/obi_xbar.sv). PendValid[m] is the state: IDLE when
0, WAIT when 1. A grant stores the index of the slave that accepted the
request, and the response returns the register to IDLE. The error responder
(ErrPend) is left out."""
from schemdraw import flow
from schemdraw import elements as elm
from schemdraw.backends import svg, svgtext
from _style import new_drawing, block, line, GREY

# schemdraw's text-size estimate parses labels as XML and fails on '&'
_text_approx_size = svgtext.text_approx_size


def _text_size_amp(text, *args, **kw):
    return _text_approx_size(text.replace("&", "8"), *args, **kw)


svgtext.text_approx_size = svg.text_approx_size = _text_size_amp

ENTRY = 0.5       # where loop-backs join the entry of a state box
TOP = 1.6         # routing line into WAIT
BOT = -8.6        # routing line back to IDLE


def arrow(d, *pts):
    if len(pts) > 2:
        line(d, *pts[:-1])
    d.add(elm.Arrow().at(pts[-2]).to(pts[-1]))


def state(d, x, name, body, top, h=1.4, w=4.6):
    st = d.add(block(flow.Box(w=w, h=h)).at((x, 0)).anchor("N")
               .label(f"$\\bf{{{name}}}$\n{body}"))
    arrow(d, (x, top), st.N)
    return st


def dec(d, xy, text, w=3.0, **exits):
    return d.add(block(flow.Decision(w=w, h=1.4, **exits), fill="white")
                 .at(xy).anchor("center").label(text))


def cond(d, xy, text, w=3.4):
    return d.add(block(flow.RoundBox(w=w, h=0.9)).at(xy).anchor("center").label(text))


def loop_back(d, frm, x_col, dx=3.2):
    lx = x_col - dx
    line(d, frm, (lx, frm[1]), (lx, ENTRY))
    arrow(d, (lx, ENTRY), (x_col, ENTRY))


def draw():
    d = new_drawing(fontsize=11)
    xi, xw = 0.0, 13.0

    # IDLE: no response owed, wait for a grant
    st = state(d, xi, "IDLE", "PendValid[m] = 0", TOP + 0.8)
    g = dec(d, (xi, -2.6), "NormalGnt[m]", w=3.2, W="0", S="1")
    arrow(d, st.S, g.N)
    loop_back(d, g.W, xi)
    c = cond(d, (xi, -5.0), "PendSlave[m] = j")
    arrow(d, g.S, c.N)
    d.add(elm.Label().at((xi + 2.0, -5.0)).label(
        "j: the slave with\nGrantM[j][m] & SReq[j] & SGnt[j]", fontsize=9, color=GREY,
        halign="left"))
    line(d, c.S, (xi, -7.2), (xi + 7.6, -7.2), (xi + 7.6, TOP), (xw, TOP))

    # WAIT: route the response of the stored slave to the master
    st = state(d, xw, "WAIT", "PendValid[m] = 1\nMRvalid[m] = SRvalid[PendSlave[m]]\n"
               "MRdata[m] = SRdata[PendSlave[m]]", TOP, h=2.4, w=7.0)
    r = dec(d, (xw, -3.8), "MRvalid[m]", w=3.2, W="0", S="1")
    arrow(d, st.S, r.N)
    loop_back(d, r.W, xw, dx=4.4)
    xb = xi - 4.4
    line(d, r.S, (xw, BOT), (xb, BOT), (xb, TOP + 0.8), (xi, TOP + 0.8))

    # reset enters IDLE
    d.add(elm.Arrow().at((xi, TOP + 2.0)).to((xi, TOP + 0.8)))
    d.add(elm.Label().at((xi, TOP + 2.3)).label("reset"))
    d.add(elm.Dot().at((xi, TOP + 0.8)))
    return d
