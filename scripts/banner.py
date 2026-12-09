#!/usr/bin/env python3
"""Generate animated terminal banners (light + dark) for a GitHub profile README."""
import pathlib, sys
from xml.sax.saxutils import escape

T = 14.5                 # loop length, seconds
W, H = 800, 300
FS, CW = 17, 10.2        # font size and forced monospace advance
X0 = 40                  # left text edge
XN = X0 + 8 * CW         # step-name column
XS = X0 + 20 * CW        # status column
XR = 760                 # right edge (worker column is right-aligned here)
Y0, LH = 76, 27          # first baseline, line height
WX, WY, WW, WH, BAR = 8, 6, 784, 288, 36

PALETTES = {
    "dark":  dict(bg="#0d1117", bar="#161b22", border="#30363d", fg="#e6edf3", dim="#8b949e",
                  green="#3fb950", amber="#d29922", red="#f85149", dot="#484f58"),
    "light": dict(bg="#ffffff", bar="#f6f8fa", border="#d0d7de", fg="#1f2328", dim="#656d76",
                  green="#1a7f37", amber="#9a6700", red="#cf222e", dot="#afb8c1"),
}

# timeline (seconds)
S1, E1 = 0.6, 1.5
S2, E2 = 1.7, 2.7
S3, KILL = 2.9, 4.9
LOST, CONN = 5.9, 6.9
S3R, E3R = 8.0, 9.2
S4, E4 = 9.5, 10.4
DONE = 10.8
FADE0, FADE1 = 13.5, 14.1


def build(p):
    css, n = [], [0]

    def pct(t):
        return f"{t / T * 100:.3f}%"

    def appear(t):
        n[0] += 1
        c = f"a{n[0]}"
        css.append(f"@keyframes {c}{{0%,{pct(t)}{{opacity:0}}{pct(t + .02)},100%{{opacity:1}}}}"
                   f".{c}{{animation:{c} {T}s linear infinite}}")
        return c

    def during(a, b):
        n[0] += 1
        c = f"t{n[0]}"
        css.append(f"@keyframes {c}{{0%,{pct(a)}{{opacity:0}}{pct(a + .02)},{pct(b)}{{opacity:1}}"
                   f"{pct(b + .02)},100%{{opacity:0}}}}"
                   f".{c}{{opacity:0;animation:{c} {T}s linear infinite}}")
        return c

    def text(x, y, s, cls):
        tl = f' textLength="{len(s) * CW:.1f}" lengthAdjust="spacing"' if len(s) > 1 else ""
        return f'<text x="{x:.1f}" y="{y}" class="{cls}"{tl}>{escape(s)}</text>'

    def y_of(i):
        return Y0 + i * LH

    def step(i, num, name, worker, t0, t1, ok=True, note=None):
        y = y_of(i)
        o = [f'<g class="{appear(t0)}">',
             text(X0, y, f"step {num}", "dim"), text(XN, y, name, "fg"),
             text(XR - len(worker) * CW, y, worker, "dim"),
             f'<g class="{during(t0, t1)}"><circle class="pulse" cx="{XS + 4:.1f}" cy="{y - 5.5}" r="4" '
             f'fill="{p["amber"]}"/>{text(XS + 2 * CW, y, "running", "amber")}</g>',
             f'<g class="{appear(t1)}">']
        if ok:
            o.append(f'<path class="mark" stroke="{p["green"]}" d="M{XS - 1:.1f},{y - 6} l4.5,4.5 l8,-10"/>')
            if note:
                o.append(text(XS + 2 * CW, y, note, "green"))
        else:
            o.append(f'<path class="mark" stroke="{p["red"]}" d="M{XS:.1f},{y - 11} l9,9 m0,-9 l-9,9"/>')
            o.append(text(XS + 2 * CW, y, "interrupted", "red"))
        o.append("</g></g>")
        return "".join(o)

    body = [
        step(0, 1, "plan", "worker-1", S1, E1),
        step(1, 2, "search", "worker-1", S2, E2),
        step(2, 3, "summarize", "worker-1", S3, KILL, ok=False),
    ]

    # the kill: a red rule that strikes across the log
    y = y_of(3)
    label = "kill -9 worker-1"
    lx = X0 + 22
    rule_x = lx + len(label) * CW + 12
    rule_len = XR - rule_x
    css.append(f"@keyframes draw{{0%,{pct(KILL)}{{stroke-dashoffset:{rule_len:.1f}}}"
               f"{pct(KILL + .35)},100%{{stroke-dashoffset:0}}}}"
               f".draw{{stroke-dasharray:{rule_len:.1f};animation:draw {T}s linear infinite}}")
    body.append(
        f'<g class="{appear(KILL)}">'
        f'<line x1="{X0}" y1="{y - 5.5}" x2="{X0 + 14}" y2="{y - 5.5}" stroke="{p["red"]}" stroke-width="2"/>'
        f'{text(lx, y, label, "red b")}'
        f'<line class="draw" x1="{rule_x:.1f}" y1="{y - 5.5}" x2="{XR}" y2="{y - 5.5}" stroke="{p["red"]}" '
        f'stroke-width="2"/></g>')

    y = y_of(4)
    a, b = "worker-1 lost", "· worker-2 connected, replaying log"
    body.append(f'<g class="{appear(LOST)}">{text(X0, y, a, "dim")}</g>'
                f'<g class="{appear(CONN)}">{text(X0 + (len(a) + 1) * CW, y, b, "dim")}</g>')

    body.append(step(5, 3, "summarize", "worker-2", S3R, E3R, note="resumed, not restarted"))
    body.append(step(6, 4, "report", "worker-2", S4, E4))

    y = y_of(7)
    final = "run complete · finished steps never re-ran"
    body.append(f'<g class="{appear(DONE)}">{text(X0, y, final, "fg b")}'
                f'<rect class="blink" x="{X0 + (len(final) + 1) * CW:.1f}" y="{y - 14}" width="9" height="18" '
                f'fill="{p["fg"]}"/></g>')

    k = KILL
    base = f"""
text{{font:{FS}px ui-monospace,SFMono-Regular,"SF Mono",Menlo,Consolas,"Liberation Mono",monospace}}
.fg{{fill:{p['fg']}}}.dim{{fill:{p['dim']}}}.green{{fill:{p['green']}}}.amber{{fill:{p['amber']}}}.red{{fill:{p['red']}}}
.b{{font-weight:600}}.mark{{fill:none;stroke-width:2.2;stroke-linecap:round;stroke-linejoin:round}}
@keyframes pulse{{0%,100%{{opacity:1}}50%{{opacity:.25}}}}.pulse{{animation:pulse 1s ease-in-out infinite}}
@keyframes blink{{0%,49%{{opacity:1}}50%,100%{{opacity:0}}}}.blink{{animation:blink 1.1s linear infinite}}
@keyframes fade{{0%,{pct(FADE0)}{{opacity:1}}{pct(FADE1)},100%{{opacity:0}}}}.content{{animation:fade {T}s linear infinite}}
@keyframes shake{{0%,{pct(k)}{{transform:translate(0,0)}}{pct(k + .06)}{{transform:translate(-5px,1px)}}{pct(k + .12)}{{transform:translate(4px,-1px)}}{pct(k + .18)}{{transform:translate(-3px,0)}}{pct(k + .24)}{{transform:translate(2px,0)}}{pct(k + .3)},100%{{transform:translate(0,0)}}}}
.win{{animation:shake {T}s linear infinite}}
@keyframes flash{{0%,{pct(k)}{{opacity:0}}{pct(k + .05)}{{opacity:.2}}{pct(k + .45)},100%{{opacity:0}}}}
.flash{{opacity:0;animation:flash {T}s linear infinite}}
"""
    reduced = "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
    alt = "Terminal log: worker-1 is killed mid-step, worker-2 replays the log and the run finishes"
    frame = f'x="{WX}" y="{WY}" width="{WW}" height="{WH}" rx="10"'
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{alt}">
<title>{alt}</title>
<style>{base}{''.join(css)}
{reduced}</style>
<clipPath id="w"><rect {frame}/></clipPath>
<g class="win">
<rect {frame} fill="{p['bg']}"/>
<g clip-path="url(#w)">
<rect x="{WX}" y="{WY}" width="{WW}" height="{BAR}" fill="{p['bar']}"/>
<rect class="flash" x="{WX}" y="{WY}" width="{WW}" height="{WH}" fill="{p['red']}"/>
</g>
<line x1="{WX}" y1="{WY + BAR}" x2="{WX + WW}" y2="{WY + BAR}" stroke="{p['border']}"/>
<rect {frame} fill="none" stroke="{p['border']}"/>
<circle cx="{WX + 20}" cy="{WY + BAR / 2}" r="5.5" fill="{p['dot']}"/><circle cx="{WX + 38}" cy="{WY + BAR / 2}" r="5.5" fill="{p['dot']}"/><circle cx="{WX + 56}" cy="{WY + BAR / 2}" r="5.5" fill="{p['dot']}"/>
<text x="{W / 2}" y="{WY + BAR / 2 + 5}" text-anchor="middle" class="dim" style="font-size:14px">run 7f3a · research-agent</text>
<g class="content">
{chr(10).join(body)}
</g>
</g>
</svg>
"""


if __name__ == "__main__":
    out = pathlib.Path(sys.argv[1])
    for name, pal in PALETTES.items():
        (out / f"banner-{name}.svg").write_text(build(pal), encoding="utf-8")
        print(name, (out / f"banner-{name}.svg").stat().st_size, "bytes")
