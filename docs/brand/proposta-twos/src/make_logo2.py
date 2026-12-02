"""Empório da Música: 'empório' + 'da música.'; o 'o' de empório vira a boca do violão."""
import sys, json
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.recordingPen import RecordingPen
B = sys.argv[1]
f = TTFont(B + "/font/Fraunces-Black-Soft.ttf"); gs = f.getGlyphSet(); cmap = f.getBestCmap(); hm = f["hmtx"]

def run(text):
    x, out = 0, []
    for ch in text:
        if ch == " ": x += hm[cmap[32]][0]; continue
        g = cmap[ord(ch)]; pen = SVGPathPen(gs); gs[g].draw(pen)
        rp = RecordingPen(); gs[g].draw(rp)
        out.append({"ch": ch, "x": x, "d": pen.getCommands(), "n": sum(1 for op, _ in rp.value if op == "closePath")})
        x += hm[g][0]
    return out, x

L1, w1 = run("empório")
L2, w2 = run("da música.")
S2 = 0.385
X2, Y2 = w1 - w2 * S2, 560
o = [p for p in L1 if p["ch"] == "o"][-1]
CX, CY = o["x"] + 523, -450
K = 6.2                       # escala do desenho da boca (unidades do violão -> unidades da fonte)
STR = [-12, -7.2, -2.4, 2.4, 7.2, 12]

def glyph(p, outer_only=False):
    d = p["d"]
    if outer_only: d = [s + "Z" for s in d.split("Z") if s.strip()][0]
    return f'<path transform="translate({p["x"]},0) scale(1,-1)" d="{d}"/>'

def hole(ink, ring, strings):
    """Boca do violão em unidades do violão: roseta, boca escura e as 6 cordas."""
    s = "".join(f'<line x1="{x}" x2="{x}" y1="-46" y2="46"/>' for x in STR)
    return (f'<circle r="42" fill="none" stroke="{ring}" stroke-width="5"/><circle r="34" fill="{ink}"/>'
            f'<g clip-path="url(#hc)" stroke="{strings}" stroke-width="2.2">{s}</g>')

def svg(ink="#2B1B12", ring="#C9653F", bg="#F3EBDD", strings=None):
    strings = strings or bg
    l1 = "".join(glyph(p, p is o) for p in L1)
    l2 = "".join(glyph(p) for p in L2)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-60 -1500 {w1+120:.0f} 2200">'
            f'<defs><clipPath id="hc"><circle r="46"/></clipPath>'
            f'<mask id="m" maskUnits="userSpaceOnUse" x="-200" y="-2000" width="{w1+400:.0f}" height="3400">'
            f'<rect x="-200" y="-2000" width="{w1+400:.0f}" height="3400" fill="#fff"/>'
            f'<circle cx="{CX}" cy="{CY}" r="{47*K}" fill="#000"/></mask></defs>'
            f'<g fill="{ink}"><g mask="url(#m)">{l1}</g>'
            f'<g transform="translate({X2:.0f},{Y2}) scale({S2})">{l2}</g></g>'
            f'<g transform="translate({CX},{CY}) scale({K})">{hole(ink, ring, strings)}</g></svg>')

if __name__ == "__main__":
    open(B + "/logo2-cor.svg", "w").write(svg())
    open(B + "/logo2.svg", "w").write(svg(ring="#2B1B12"))
    open(B + "/logo2-escuro.svg", "w").write(svg(ink="#F3EBDD", ring="#C9653F", bg="#1E1611", strings="#1E1611"))
    json.dump({"L1": L1, "L2": L2, "w1": w1, "X2": X2, "Y2": Y2, "S2": S2, "CX": CX, "CY": CY, "K": K, "o": L1.index(o)},
              open(B + "/wordmark2.json", "w"))
    print("ok", w1, w2 * S2, X2)
