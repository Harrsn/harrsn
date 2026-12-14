#!/usr/bin/env python3
"""Render the Wireshark-style profile header.

    python3 scripts/build_hero.py
      -> assets/hero-light.svg
      -> assets/hero-dark.svg

Packets arrive one at a time, packet 7 gets selected, then its decode tree
and hex dump fill in. Pure CSS (no JS) so it animates inside GitHub's <img>.
Plays once and holds the final frame; honours prefers-reduced-motion.

Everything you'd want to edit is in PACKETS, TREE and PAYLOAD below.
"""
from __future__ import annotations

import html
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets"

# ── content ─────────────────────────────────────────────────────────────
FILTER = "ip.dst == harrsn && !(tcp.analysis.retransmission)"
FILENAME = "harrsn-career.pcapng"

# (time, source, destination, protocol, colour-rule, info)
PACKETS = [
    ("2021.081", "bridgevalley.edu", "harrsn",       "TLSv1.3", "tls",  "Certificate: A.A.S. Cyber Security & Network Technology"),
    ("2023.917", "securenet.wv",     "harrsn",       "DHCP",    "udp",  "DHCP Offer   — role it-helpdesk-technician"),
    ("2023.918", "harrsn",           "securenet.wv", "DHCP",    "udp",  "DHCP Request — accepted"),
    ("2024.500", "core-rtr01",       "harrsn",       "BGP",     "tcp",  "UPDATE: +network-engineer  (OLTs, MikroTik, VoIP)"),
    ("2024.880", "qube.pbx",         "harrsn",       "SIP",     "tcp",  "INVITE sip:harrsn — hosted PBX builds, ANI/CNAM"),
    ("2025.780", "dzs-olt",          "calix-olt",    "GPON",    "http", "ONT migration complete — DZS → Calix"),
    ("2026.000", "securenet.wv",     "harrsn",       "HTTP",    "http", "HTTP/1.1 200 OK  (senior-systems-engineer)"),
    ("2026.620", "isc2.org",         "harrsn",       "TLSv1.3", "tls",  "Certificate: SSCP — verify return: 0 (ok)"),
    ("2026.950", "you",              "harrsn",       "TCP",     "syn",  "[SYN] Seq=0 — say hi in the guestbook ↓"),
]
SELECTED = 6  # zero-based index into PACKETS

# (indent, arrow, text, is_expert)
TREE = [
    (0, "▸", "Frame 7: 1337 bytes on wire (10696 bits), 1337 bytes captured", False),
    (0, "▸", "Ethernet II, Src: SecureNet_fi:be:r0, Dst: Harrsn_30:4w:v0", False),
    (0, "▸", "Internet Protocol Version 4, Src: 10.3.0.4, Dst: korodi.us", False),
    (0, "▾", "Korodi Profile Protocol", False),
    (1, "",  "Name: Harrison Korodi (harrsn)", False),
    (1, "",  "Role: Senior Systems Engineer @ SecureNet Fiber [since 2026-01]", False),
    (1, "",  "Location: South Charleston, WV", False),
    (1, "▸", "Stack: Python, FastAPI, Flask, PostgreSQL, Docker, Caddy, Linux", False),
    (1, "▸", "Network: Calix OLTs, MikroTik, UniFi, LibreQoS, QuBe/SIP", False),
    (1, "▸", "Cloud: Microsoft 365, Entra ID, Power Automate, DigitalOcean", False),
    (1, "",  "Homelab: Tailscale · media stack · game servers", False),
    (1, "",  "[Expert Info (Chat): currently building — open to interesting problems]", True),
]
HIGHLIGHT_FIELD = 4  # TREE index shown as the selected field

NAME = b"Harrison Korodi"
PAYLOAD = (b"KPP\x01\x00" + bytes([len(NAME)]) + NAME + b"\x00\x06harrsn"
           + b"\x01\x1aSr Systems Eng @ SecureNet" + b"\x02\x14South Charleston, WV")
HL_START = 6
HL_END = HL_START + len(NAME)

# ── themes ──────────────────────────────────────────────────────────────
THEMES = {
    "light": dict(
        win="#ffffff", border="#c7c7c7", chrome="#ececec", title="#4d4d4d",
        fbar="#e6f7e6", fbord="#8fd18f", text="#1a1a1a", dim="#888888", head="#f2f2f2", headtx="#333333",
        sep="#c7c7c7", sel="#3874d8", seltx="#ffffff", field="#cfe0fb", arrow="#666666", expert="#2a8a2a",
        rows=dict(tls="#e7e6ff", udp="#daeeff", tcp="#fff3d6", http="#e4ffc7", syn="#a0a0a0"),
        rowtx=dict(syn="#1a1a1a"),
    ),
    "dark": dict(
        win="#1e1f22", border="#3a3d42", chrome="#2b2d31", title="#b5b8bd",
        fbar="#1d3320", fbord="#3d7a45", text="#e3e5e8", dim="#7d828a", head="#2b2d31", headtx="#c9ccd1",
        sep="#3a3d42", sel="#2f63c4", seltx="#ffffff", field="#26406b", arrow="#9aa0a6", expert="#5ad16a",
        rows=dict(tls="#2f2b52", udp="#1c344d", tcp="#4a3c1c", http="#283f1d", syn="#4b4e54"),
        rowtx=dict(syn="#e3e5e8"),
    ),
}

W = 860
SANS = "-apple-system,BlinkMacSystemFont,'Segoe UI','Noto Sans',Helvetica,Arial,sans-serif"
MONO = "ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,'Liberation Mono',monospace"

# ── timing (ms) ─────────────────────────────────────────────────────────
T0, T_PKT, T_SEL_PAUSE, T_TREE, T_HEX = 500, 260, 450, 70, 90


def e(s: str) -> str:
    return html.escape(s, quote=False)


def build(theme: str) -> str:
    c = THEMES[theme]
    o: list[str] = []
    css: list[str] = []
    n = 0

    def anim(at_ms: int) -> str:
        nonlocal n
        n += 1
        css.append(f".a{n}{{animation:in .18s ease-out {at_ms}ms forwards}}")
        return f"h a{n}"

    o.append(f'<rect x=".5" y=".5" width="{W - 1}" height="__H1__" rx="8" fill="{c["win"]}" stroke="{c["border"]}"/>')
    o.append(f'<path d="M1 9a8 8 0 0 1 8-8h{W - 18}a8 8 0 0 1 8 8v19H1z" fill="{c["chrome"]}"/>')
    o.append('<circle cx="16" cy="14" r="5.5" fill="#ff5f57"/><circle cx="34" cy="14" r="5.5" fill="#febc2e"/>'
             '<circle cx="52" cy="14" r="5.5" fill="#28c840"/>')
    o.append(f'<text class="s b" x="{W / 2}" y="18" text-anchor="middle" fill="{c["title"]}">{FILENAME}</text>')

    # display filter
    o.append(f'<rect x="8" y="34" width="{W - 16}" height="24" rx="3" fill="{c["fbar"]}" stroke="{c["fbord"]}"/>')
    o.append(f'<text class="m" x="16" y="50" fill="{c["text"]}">{e(FILTER)}</text>')

    # packet list
    y0 = 66
    cols = [12, 48, 116, 262, 380, 452]
    o.append(f'<rect x="8" y="{y0}" width="{W - 16}" height="20" fill="{c["head"]}"/>')
    for x, h in zip(cols, ["No.", "Time", "Source", "Destination", "Protocol", "Info"]):
        o.append(f'<text class="s b" x="{x + 4}" y="{y0 + 14}" fill="{c["headtx"]}">{h}</text>')

    t = T0
    y = y0 + 20
    sel_y = 0
    for i, (tm, src, dst, proto, rule, info) in enumerate(PACKETS):
        fg = c["rowtx"].get(rule, c["text"])
        o.append(f'<g class="{anim(t)}"><rect x="8" y="{y}" width="{W - 16}" height="19" fill="{c["rows"][rule]}"/>')
        for x, v in zip(cols, [str(i + 1), tm, src, dst, proto, info]):
            o.append(f'<text class="s" x="{x + 4}" y="{y + 14}" fill="{fg}">{e(v)}</text>')
        o.append("</g>")
        if i == SELECTED:
            sel_y = y
        t += T_PKT
        y += 19
    capture_done = t

    # selection overlay on the chosen packet
    t += T_SEL_PAUSE
    tm, src, dst, proto, _, info = PACKETS[SELECTED]
    o.append(f'<g class="{anim(t)}"><rect x="8" y="{sel_y}" width="{W - 16}" height="19" fill="{c["sel"]}"/>')
    for x, v in zip(cols, [str(SELECTED + 1), tm, src, dst, proto, info]):
        o.append(f'<text class="s" x="{x + 4}" y="{sel_y + 14}" fill="{c["seltx"]}">{e(v)}</text>')
    o.append("</g>")
    t += 300

    # decode tree
    y += 6
    o.append(f'<line x1="8" x2="{W - 8}" y1="{y}" y2="{y}" stroke="{c["sep"]}"/>')
    y += 4
    for i, (lvl, arrow, txt, expert) in enumerate(TREE):
        o.append(f'<g class="{anim(t)}">')
        if i == HIGHLIGHT_FIELD:
            o.append(f'<rect x="8" y="{y}" width="{W - 16}" height="18" fill="{c["field"]}"/>')
        x = 14 + lvl * 18
        o.append(f'<text class="s" x="{x}" y="{y + 13}" fill="{c["arrow"]}">{arrow}</text>')
        o.append(f'<text class="s" x="{x + 14}" y="{y + 13}" fill="{c["expert"] if expert else c["text"]}">{e(txt)}</text>')
        o.append("</g>")
        t += T_TREE
        y += 18

    # hex dump
    y += 6
    o.append(f'<line x1="8" x2="{W - 8}" y1="{y}" y2="{y}" stroke="{c["sep"]}"/>')
    y += 4
    for row in range(0, len(PAYLOAD), 16):
        chunk = PAYLOAD[row:row + 16]
        o.append(f'<g class="{anim(t)}"><text class="m" x="16" y="{y + 13}" fill="{c["dim"]}">{row:04x}</text>')
        for j, b in enumerate(chunk):
            k = row + j
            xh = 64 + j * 24 + (8 if j >= 8 else 0)
            xa = 480 + j * 7.6
            if HL_START <= k < HL_END:
                o.append(f'<rect x="{xh - 2}" y="{y + 1}" width="22" height="16" fill="{c["field"]}"/>')
                o.append(f'<rect x="{xa - 0.3:.1f}" y="{y + 1}" width="7.6" height="16" fill="{c["field"]}"/>')
            o.append(f'<text class="m" x="{xh}" y="{y + 13}" fill="{c["text"]}">{b:02x}</text>')
            ch = chr(b) if 32 <= b < 127 else "·"
            o.append(f'<text class="m" x="{xa:.1f}" y="{y + 13}" fill="{c["text"]}">{e(ch)}</text>')
        o.append("</g>")
        t += T_HEX
        y += 18

    # status bar: red "capturing" pulse while packets arrive, then goes green
    y += 6
    o.append(f'<path d="M1 {y}h{W - 2}v13a8 8 0 0 1-8 8H9a8 8 0 0 1-8-8z" fill="{c["chrome"]}"/>')
    pulses = max(2, capture_done // 400)
    css.append(f".rec{{animation:pulse .4s ease-in-out 0s {pulses} alternate,green 0s {capture_done}ms forwards}}")
    o.append(f'<circle class="rec" cx="18" cy="{y + 11}" r="5" fill="#e5484d"/>')
    css.append(f".st1{{animation:out 0s {t}ms forwards}}")
    o.append(f'<text class="s st1" x="30" y="{y + 15}" fill="{c["title"]}">Capturing from en0 · fiber-uplink …</text>')
    o.append(f'<text class="s {anim(t)}" x="30" y="{y + 15}" fill="{c["title"]}">Name (kpp.name), {len(NAME)} bytes</text>')
    o.append(f'<text class="s" x="{W - 14}" y="{y + 15}" fill="{c["title"]}" text-anchor="end">'
             f'Packets: {len(PACKETS)} · Displayed: {len(PACKETS)} (100.0%) · Profile: Default</text>')
    H = y + 22

    style = f"""
.s{{font:12.5px {SANS};white-space:pre}}.b{{font-weight:600}}
.m{{font:12.5px {MONO};white-space:pre}}
.h{{opacity:0}}
@keyframes in{{from{{opacity:0;transform:translateY(3px)}}to{{opacity:1;transform:none}}}}
@keyframes out{{to{{opacity:0}}}}
@keyframes pulse{{from{{opacity:1}}to{{opacity:.25}}}}
@keyframes green{{to{{fill:#28c840;opacity:1}}}}
@media (prefers-reduced-motion:reduce){{.h{{animation:none!important;opacity:1}}.st1{{display:none}}.rec{{animation:none;fill:#28c840}}}}
""" + "\n".join(css)

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="t d">\n'
        f"<title id=\"t\">{FILENAME}</title>\n"
        "<desc id=\"d\">Wireshark-style capture of Harrison Korodi's career: A.A.S. from BridgeValley, help desk at SecureNet Fiber "
        "in 2023, network engineer in 2024, DZS to Calix migration, Senior Systems Engineer in 2026, ISC2 SSCP. "
        "The decoded profile lists his stack.</desc>\n"
        f"<style>{style}</style>\n" + "\n".join(o).replace("__H1__", str(H - 1)) + "\n</svg>\n"
    )


if __name__ == "__main__":
    ASSETS.mkdir(parents=True, exist_ok=True)
    for theme in THEMES:
        p = ASSETS / f"hero-{theme}.svg"
        p.write_text(build(theme), encoding="utf-8")
        print(f"wrote {p}")
