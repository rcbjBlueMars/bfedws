#!/usr/bin/env python3
"""
Render a walkthrough of the Brainfuck HTTP server, as HTML (for browsers) or
GitHub-flavored Markdown (for the repo).

It drives the SAME generator as the committed bf/httpd.bf (tools/gen_httpd.py),
reading the annotation marks it records, so the Brainfuck shown here is the real
emitted code, never a hand-written stand-in. Consecutive identical-titled marks
(the per-cell parse/route loops) are collapsed to "shown once · emitted xN".

Usage:
  python3 tools/annotate.py --format html > docs/httpd.annotated.html
  python3 tools/annotate.py --format md   > docs/httpd.annotated.md
"""
import html
import sys

sys.path.insert(0, "tools")
import gen_httpd
from bfasm import (REG_LSB, DEREF, TRIG, DEREF_BIT)

MAXBF = 720   # chars of Brainfuck to show per card before truncating


def group(segments):
    """Collapse runs of consecutive segments that share a title.

    A loop is emitted as a short init/prose mark plus N near-identical
    iteration marks. Show the longest segment (a real, full iteration) as the
    representative, and count only the "full" segments (within half the longest)
    so the x-count reflects iterations, not the tiny init mark."""
    runs = []
    for s in segments:
        if runs and runs[-1][0]["title"] == s["title"]:
            runs[-1].append(s)
        else:
            runs.append([s])
    out = []
    for run in runs:
        rep = max(run, key=lambda s: len(s["bf"]))
        maxlen = len(rep["bf"])
        full = sum(1 for s in run if len(s["bf"]) >= max(1, maxlen // 2))
        first = next((s for s in run if s["note"]), run[0])
        out.append({"title": run[0]["title"], "note": first["note"],
                    "pseudo": first["pseudo"], "bf": rep["bf"],
                    "count": full, "total": sum(len(s["bf"]) for s in run)})
    return out


def bf_block(bf):
    shown = bf if len(bf) <= MAXBF else bf[:MAXBF]
    tail = "" if len(bf) <= MAXBF else f"\n… {len(bf):,} instructions in this step"
    return html.escape(shown) + html.escape(tail)


CONTROL_ROWS = [
    ("rax", REG_LSB["rax"], "syscall number in, return value out"),
    ("rdi", REG_LSB["rdi"], "arg 1"),
    ("rsi", REG_LSB["rsi"], "arg 2"),
    ("rdx", REG_LSB["rdx"], "arg 3"),
    ("r10", REG_LSB["r10"], "arg 4"),
    ("r8",  REG_LSB["r8"],  "arg 5"),
    ("r9",  REG_LSB["r9"],  "arg 6"),
]

CSS = """
:root{--bg:#0d1117;--card:#161b22;--line:#30363d;--fg:#e6edf3;--mut:#8b949e;
--acc:#f0883e;--bf:#7ee787;--code:#79c0ff}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);
font:16px/1.6 -apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif}
.wrap{max-width:900px;margin:0 auto;padding:40px 24px 80px}
h1{font-size:34px;margin:0 0 6px}
.sub{color:var(--mut);margin:0 0 28px}
.badges{display:flex;flex-wrap:wrap;gap:10px;margin:0 0 34px}
.badge{background:var(--card);border:1px solid var(--line);border-radius:8px;
padding:10px 14px}
.badge b{display:block;font-size:22px;color:var(--acc)}
.badge span{color:var(--mut);font-size:13px}
.legend code,.ctrl code{color:var(--code)}
.ctrl{width:100%;border-collapse:collapse;margin:14px 0 40px;font-size:14px}
.ctrl th,.ctrl td{border:1px solid var(--line);padding:8px 10px;text-align:left}
.ctrl th{background:var(--card);color:var(--mut);font-weight:600}
.ctrl code{font-family:ui-monospace,SFMono-Regular,Menlo,monospace}
h2{font-size:15px;color:var(--mut);text-transform:uppercase;letter-spacing:.08em;
border-bottom:1px solid var(--line);padding-bottom:8px;margin:44px 0 20px}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;
padding:20px 22px;margin:0 0 18px}
.card h3{margin:0 0 4px;font-size:19px}
.card h3 .n{color:var(--acc);font-variant-numeric:tabular-nums;margin-right:10px}
.rep{color:var(--mut);font-size:13px;margin:0 0 12px}
.note{margin:0 0 14px}
.pseudo{background:#0d1117;border:1px solid var(--line);border-left:3px solid var(--code);
border-radius:6px;padding:10px 12px;margin:0 0 12px;color:var(--code);
font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:13.5px;
white-space:pre-wrap}
.bf{background:#0d1117;border:1px solid var(--line);border-radius:6px;
padding:12px;color:var(--bf);font-family:ui-monospace,SFMono-Regular,Menlo,monospace;
font-size:13px;line-height:1.5;white-space:pre-wrap;word-break:break-all;
overflow-wrap:anywhere}
.lbl{color:var(--mut);font-size:12px;text-transform:uppercase;letter-spacing:.07em;
margin:0 0 6px}
footer{color:var(--mut);font-size:13px;margin-top:40px;border-top:1px solid var(--line);
padding-top:18px}
a{color:var(--acc)}
"""


def render_html(groups, code, n_instr):
    rows = []
    rows.append("<!doctype html><html lang=en><head><meta charset=utf-8>")
    rows.append("<meta name=viewport content='width=device-width,initial-scale=1'>")
    rows.append("<title>bfedws — the Brainfuck HTTP server, annotated</title>")
    rows.append(f"<style>{CSS}</style></head><body><div class=wrap>")

    rows.append("<h1>bfedws, annotated</h1>")
    rows.append("<p class=sub>An HTTP server written in Brainfuck. This page is "
                "generated from the same source as <code>bf/httpd.bf</code>, so "
                "every Brainfuck snippet below is the real emitted code.</p>")

    rows.append("<div class=badges>")
    rows.append(f"<div class=badge><b>{len(code):,}</b><span>bytes of Brainfuck</span></div>")
    rows.append(f"<div class=badge><b>{n_instr:,}</b><span>BF instructions</span></div>")
    rows.append(f"<div class=badge><b>{len(groups)}</b><span>annotated steps</span></div>")
    rows.append(f"<div class=badge><b>8</b><span>distinct commands used</span></div>")
    rows.append("</div>")

    rows.append("<p class=legend>Brainfuck has eight commands: "
                "<code>&gt;</code> <code>&lt;</code> move the data pointer, "
                "<code>+</code> <code>-</code> change the cell under it, "
                "<code>.</code> <code>,</code> do byte I/O, and "
                "<code>[</code> <code>]</code> loop while the current cell is "
                "non-zero. That is the entire language.</p>")

    rows.append("<h2>The syscall control block</h2>")
    rows.append("<p>The compiler (<code>tools/bfc.py</code>) reserves the cells "
                "just left of cell 0 as a syscall FFI. Each 64-bit register is 8 "
                "little-endian cells, so one <code>mov</code> loads it. Running "
                "<code>.</code> while the data pointer is on the trigger cell fires "
                "a real <code>syscall</code> with those values. No memory "
                "corruption, no shellcode — just a compiled <code>syscall</code> "
                "instruction.</p>")
    rows.append("<table class=ctrl><tr><th>register</th><th>cells (offset from cell 0)</th><th>meaning</th></tr>")
    for name, lsb, meaning in CONTROL_ROWS:
        rows.append(f"<tr><td><code>{name}</code></td>"
                    f"<td><code>{lsb} … {lsb+7}</code></td><td>{meaning}</td></tr>")
    rows.append(f"<tr><td><code>DEREF</code></td><td><code>{DEREF}</code></td>"
                "<td>bitfield: a set bit means that arg is a tape offset; the "
                "runtime adds the tape base. Cleared after each syscall.</td></tr>")
    rows.append(f"<tr><td><code>TRIG</code></td><td><code>{TRIG}</code></td>"
                "<td><code>.</code> here fires the syscall instead of writing a byte.</td></tr>")
    rows.append("</table>")

    rows.append("<h2>The program, step by step</h2>")
    for i, g in enumerate(groups, 1):
        rows.append("<div class=card>")
        rows.append(f"<h3><span class=n>{i:02d}</span>{html.escape(g['title'])}</h3>")
        if g["count"] > 1:
            rows.append(f"<p class=rep>shown once · emitted ×{g['count']} "
                        f"({g['total']:,} instructions across the loop)</p>")
        if g["note"]:
            rows.append(f"<p class=note>{html.escape(g['note'])}</p>")
        if g["pseudo"]:
            rows.append(f"<div class=pseudo>{html.escape(g['pseudo'])}</div>")
        rows.append("<p class=lbl>Brainfuck emitted</p>")
        rows.append(f"<div class=bf>{bf_block(g['bf'])}</div>")
        rows.append("</div>")

    rows.append("<footer>Generated by <code>tools/annotate.py</code> from "
                "<code>tools/gen_httpd.py</code>. Regenerate with "
                "<code>make annotate</code>.</footer>")
    rows.append("</div></body></html>")
    return "\n".join(rows)


def bf_md(bf):
    """Brainfuck for a Markdown code fence: truncate, then hard-wrap for reading.
    (Brainfuck ignores newlines, so wrapping does not change the program.)"""
    shown = bf if len(bf) <= MAXBF else bf[:MAXBF]
    lines = [shown[i:i + 76] for i in range(0, len(shown), 76)] or [""]
    if len(bf) > MAXBF:
        lines.append(f"… {len(bf):,} instructions in this step (wrapped for display)")
    return "\n".join(lines)


def render_md(groups, code, n_instr):
    out = []
    out.append("# bfedws, annotated\n")
    out.append("An HTTP server written in Brainfuck. This document is generated from "
               "the same source as [`bf/httpd.bf`](../bf/httpd.bf), so every "
               "Brainfuck snippet below is the real emitted code — regenerate it with "
               "`make annotate`.\n")

    out.append("| metric | value |")
    out.append("| --- | ---: |")
    out.append(f"| bytes of Brainfuck | {len(code):,} |")
    out.append(f"| BF instructions | {n_instr:,} |")
    out.append(f"| annotated steps | {len(groups)} |")
    out.append(f"| distinct commands used | 8 |\n")

    out.append("> [!NOTE]")
    out.append("> Brainfuck has eight commands: `>` `<` move the data pointer, "
               "`+` `-` change the cell under it, `.` `,` do byte I/O, and "
               "`[` `]` loop while the current cell is non-zero. That is the entire "
               "language.\n")

    out.append("## The syscall control block\n")
    out.append("The compiler ([`tools/bfc.py`](../tools/bfc.py)) reserves the cells "
               "just left of cell 0 as a syscall FFI. Each 64-bit register is 8 "
               "little-endian cells, so one `mov` loads it. Running `.` while the data "
               "pointer is on the trigger cell fires a real `syscall` with those "
               "values. **No memory corruption, no shellcode** — just a compiled "
               "`syscall` instruction.\n")
    out.append("| register | cells (offset from cell 0) | meaning |")
    out.append("| --- | --- | --- |")
    for name, lsb, meaning in CONTROL_ROWS:
        out.append(f"| `{name}` | `{lsb} … {lsb+7}` | {meaning} |")
    out.append(f"| `DEREF` | `{DEREF}` | bitfield: a set bit means that arg is a tape "
               "offset; the runtime adds the tape base. Cleared after each syscall. |")
    out.append(f"| `TRIG` | `{TRIG}` | `.` here fires the syscall instead of writing a "
               "byte. |\n")

    out.append("## The program, step by step\n")
    for i, g in enumerate(groups, 1):
        out.append(f"### {i:02d}. {g['title']}\n")
        if g["count"] > 1:
            out.append(f"_shown once · emitted ×{g['count']} "
                       f"({g['total']:,} instructions across the loop)_\n")
        if g["note"]:
            out.append(g["note"] + "\n")
        if g["pseudo"]:
            out.append("```text\n" + g["pseudo"] + "\n```\n")
        n = len(g["bf"])
        out.append(f"<details><summary>Brainfuck emitted — {n:,} "
                   f"instruction{'' if n == 1 else 's'}</summary>\n")
        out.append("```text\n" + bf_md(g["bf"]) + "\n```\n")
        out.append("</details>\n")

    out.append("---\n")
    out.append("_Generated by [`tools/annotate.py`](../tools/annotate.py) from "
               "[`tools/gen_httpd.py`](../tools/gen_httpd.py)._")
    return "\n".join(out)


def main():
    fmt = "html"
    if "--format" in sys.argv:
        fmt = sys.argv[sys.argv.index("--format") + 1]
    elif "--md" in sys.argv:
        fmt = "md"

    b = gen_httpd.build()
    code = b.code()
    segs = b.segments()
    assert "".join(s["bf"] for s in segs) == code, "segments must reconstruct code"
    groups = group(segs)
    n_instr = sum(code.count(c) for c in "+-<>[].,")

    render = {"html": render_html, "md": render_md}[fmt]
    sys.stdout.write(render(groups, code, n_instr))


if __name__ == "__main__":
    main()
