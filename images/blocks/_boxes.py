"""Small helpers for box-and-arrow figures: centred boxes with text, arrows
and labels, in the shared book style."""
from schemdraw import elements as elm, flow
from schemdraw.backends import svg, svgtext
from _style import new_drawing, block, GREY, INK, RED, RED_FILL, FILL

# schemdraw's text-size estimate parses labels as XML and fails on '&'.
_approx = svgtext.text_approx_size


def _amp(text, *a, **kw):
    return _approx(text.replace("&", "8"), *a, **kw)


svgtext.text_approx_size = svg.text_approx_size = _amp


def box(d, x, y, w, h, text, hot=False, dashed=False, size=12):
    el = flow.Box(w=w, h=h).at((x, y)).anchor("center")
    el = block(el, fill=RED_FILL, edge=RED) if hot else block(el)
    if dashed:
        el = el.linestyle("--")
    d.add(el)
    if text:
        d.add(elm.Label().at((x, y)).label(text, fontsize=size))


def text(d, xy, s, **kw):
    kw.setdefault("fontsize", 11)
    d.add(elm.Label().at(xy).label(s, **kw))


def arrow(d, a, b, color=INK, both=False):
    el = elm.Arrow().at(a).to(b).color(color)
    if both:
        el = elm.ArrowBoth if False else el
    d.add(el)


def line(d, a, b, color=INK):
    d.add(elm.Line().at(a).to(b).color(color))


def new():
    d = new_drawing()
    d.config(unit=2.5, fontsize=11)
    return d
