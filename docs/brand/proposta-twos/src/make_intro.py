"""Gera emporio/static/intro.js: abertura com a marca (F5) e violão tocando (nova conversa)."""
import sys, json
B, OUT = sys.argv[1], sys.argv[2]
W = json.load(open(B + "/wordmark2.json"))
def g(p, outer=False):
    d = p["d"]
    if outer: d = [s + "Z" for s in d.split("Z") if s.strip()][0]
    return f'<g class="l1"><path transform="translate({p["x"]},0) scale(1,-1)" d="{d}"/></g>'
l1 = "".join(g(p, i == W["o"]) for i, p in enumerate(W["L1"]))
l2 = "".join(f'<path transform="translate({p["x"]},0) scale(1,-1)" d="{p["d"]}"/>' for p in W["L2"])
STR = [-12, -7.2, -2.4, 2.4, 7.2, 12]
hole = ('<circle r="42" fill="none" stroke="var(--terra)" stroke-width="5"/><circle r="34" fill="var(--hole)"/>'
        '<g clip-path="url(#ti-hc)" stroke="var(--str)" stroke-width="2.2">'
        + "".join(f'<line x1="{x}" x2="{x}" y1="-46" y2="46"/>' for x in STR) + '</g>')
body = '''<g class="gbody">
 <rect x="-17" y="-310" width="34" height="240" rx="6" fill="var(--neck)"/>
 <rect x="-30" y="-382" width="60" height="84" rx="20" fill="var(--head)"/>
 <g fill="var(--ipe)"><circle cx="-38" cy="-366" r="7"/><circle cx="-38" cy="-340" r="7"/><circle cx="-38" cy="-314" r="7"/><circle cx="38" cy="-366" r="7"/><circle cx="38" cy="-340" r="7"/><circle cx="38" cy="-314" r="7"/></g>
 <g stroke="var(--str)" stroke-width="3" opacity=".5"><line x1="-17" x2="17" y1="-260" y2="-260"/><line x1="-17" x2="17" y1="-215" y2="-215"/><line x1="-17" x2="17" y1="-173" y2="-173"/><line x1="-17" x2="17" y1="-134" y2="-134"/></g>
 <g fill="var(--terra)"><ellipse cx="0" cy="-40" rx="88" ry="78"/><ellipse cx="0" cy="100" rx="112" ry="100"/><rect x="-70" y="-20" width="140" height="80"/></g>
 <path d="M 40,-80 C 70,-60 80,-10 60,20" fill="none" stroke="var(--str)" stroke-width="6" stroke-linecap="round" opacity=".35"/>
 <rect x="-40" y="112" width="80" height="16" rx="8" fill="var(--hole)"/>
</g>'''
guitar = body + f'<g class="ghole">{hole}</g><g class="gstr" stroke="var(--str)" stroke-width="2.2" fill="none"></g>'
js = open(B + "/intro_tpl.js").read()
for k, v in {"%L1%": l1, "%L2%": l2, "%GUITAR%": guitar, "%X2%": f'{W["X2"]:.0f}', "%Y2%": str(W["Y2"]),
             "%S2%": str(W["S2"]), "%CX%": str(W["CX"]), "%CY%": str(W["CY"]), "%K%": str(W["K"]),
             "%HR%": str(47 * W["K"]), "%W1%": f'{W["w1"]+120:.0f}'}.items():
    js = js.replace(k, v)
open(OUT, "w").write(js); print("ok", len(js))
