#!/usr/bin/env python3
"""
bfasm - a tiny macro-assembler that EMITS Brainfuck source.

Writing a syscall-driven HTTP server directly in `+-<>[].,` by hand would be
miserable, so we generate it. This is ordinary code generation: every method
appends stock Brainfuck. The output is committed as bf/*.bf and is what the
compiler (tools/bfc.py) actually builds, so the repo contains real Brainfuck.

It tracks the data-pointer position so callers address cells by absolute index.
Negative indices are the syscall control block understood by bfc.py:

    reg LSB cell:  rax=-8 rdi=-16 rsi=-24 rdx=-32 r10=-40 r8=-48 r9=-56
    DEREF = -57    TRIG = -58

Convention here: cells >= 0 are data/scratch the program owns; pick a scratch
region well above any buffers you use.
"""
from contextlib import contextmanager

REG_LSB = {"rax": -8, "rdi": -16, "rsi": -24, "rdx": -32,
           "r10": -40, "r8": -48, "r9": -56}
DEREF, TRIG = -57, -58
DEREF_BIT = {"rdi": 1, "rsi": 2, "rdx": 4, "r10": 8, "r8": 16, "r9": 32}


class BF:
    def __init__(self):
        self.out = []
        self.pos = 0
        self.marks = []     # (title, note, pseudo, start_index) for annotation

    def code(self):
        return "".join(self.out)

    def mark(self, title, note="", pseudo=""):
        """Record an annotation boundary. The BF emitted until the next mark()
        (or end) is attributed to this label. Purely for docs; emits nothing."""
        self.marks.append((title, note, pseudo, len(self.out)))

    def segments(self):
        """Return [{title,note,pseudo,bf}] covering the whole program in order.
        Concatenating the bf fields reproduces code() exactly."""
        segs = []
        for i, (title, note, pseudo, start) in enumerate(self.marks):
            end = self.marks[i + 1][3] if i + 1 < len(self.marks) else len(self.out)
            segs.append({"title": title, "note": note, "pseudo": pseudo,
                         "bf": "".join(self.out[start:end])})
        return segs

    def comment(self, text):
        # BF ignores any non-command byte; keep comments to "safe" chars.
        safe = "".join(c for c in text if c not in "+-<>[].,")
        self.out.append(f"\n  {safe}\n")

    # ---- pointer / cell primitives ----
    def goto(self, cell):
        d = cell - self.pos
        self.out.append(">" * d if d > 0 else "<" * (-d))
        self.pos = cell

    def _delta(self, n):
        n &= 0xff
        if n == 0:
            return
        self.out.append("+" * n if n <= 128 else "-" * (256 - n))

    def add(self, cell, n):
        self.goto(cell)
        if n >= 0:
            self._delta(n & 0xff)
        else:
            self._delta((-n) and (256 - ((-n) & 0xff)) or 0)

    def zero(self, cell):
        self.goto(cell)
        self.out.append("[-]")

    def setb(self, cell, v):
        self.zero(cell)
        self._delta(v & 0xff)

    def out_cell(self, cell):
        self.goto(cell)
        self.out.append(".")

    def in_cell(self, cell):
        self.goto(cell)
        self.out.append(",")

    # ---- control flow ----
    @contextmanager
    def loop(self, cell):
        self.goto(cell)
        self.out.append("[")
        yield
        self.goto(cell)
        self.out.append("]")

    def copy(self, src, dst, tmp):
        """dst = src, preserving src (clobbers tmp)."""
        self.zero(dst)
        self.zero(tmp)
        with self.loop(src):
            self.add(src, -1)
            self.add(dst, 1)
            self.add(tmp, 1)
        with self.loop(tmp):
            self.add(tmp, -1)
            self.add(src, 1)

    def move(self, src, dst):
        """dst += src, zeroing src."""
        with self.loop(src):
            self.add(src, -1)
            self.add(dst, 1)

    # ---- syscall control block ----
    def set_reg(self, reg, value):
        lsb = REG_LSB[reg]
        for i in range(8):
            self.setb(lsb + i, (value >> (8 * i)) & 0xff)

    def set_ptr(self, reg, cell_offset):
        """Point a syscall arg at tape cell `cell_offset` (runtime adds base)."""
        self.set_reg(reg, cell_offset & 0xffffffffffffffff)
        # OR the deref bit into DEREF (DEREF starts a call cleared)
        self.add(DEREF, DEREF_BIT[reg])

    def syscall(self):
        """Fire the syscall: registers must already be set. Return in rax cells."""
        self.goto(TRIG)
        self.out.append(".")

    # ---- higher-level helpers for the server generator ----
    def set_bytes(self, start, data):
        """Write a byte sequence into consecutive cells start, start+1, ..."""
        for i, byte in enumerate(data):
            self.setb(start + i, byte)

    def save_ret(self, dst_region, tmp):
        """Copy the 8 rax (return-value) cells into a stable scratch region."""
        for i in range(8):
            self.copy(REG_LSB["rax"] + i, dst_region + i, tmp)

    def load_reg_from(self, reg, src_region, tmp):
        """Load a register's 8 cells from a scratch region (e.g. a saved fd)."""
        for i in range(8):
            self.copy(src_region + i, REG_LSB[reg] + i, tmp)

    def set_reg_from_cell(self, reg, cell, tmp):
        """Set a register to the unsigned byte in `cell` (high 7 bytes zero)."""
        lsb = REG_LSB[reg]
        for i in range(8):
            self.setb(lsb + i, 0)
        self.copy(cell, lsb, tmp)

    # ---- comparison / boolean helpers (all preserve their source cells) ----
    def eq_const(self, src, k, dst, t1, t2):
        """dst = 1 if src == k else 0."""
        self.copy(src, t1, t2)
        self.add(t1, -k)
        self.setb(dst, 1)
        with self.loop(t1):
            self.setb(t1, 0)
            self.setb(dst, 0)

    def or_into(self, dst, src, t1, t2):
        """dst = dst OR (src != 0)."""
        self.copy(src, t1, t2)
        with self.loop(t1):
            self.setb(t1, 0)
            self.setb(dst, 1)

    @contextmanager
    def if_nonzero(self, cond):
        """Run the body once if cond != 0 (consumes cond)."""
        self.goto(cond)
        self.out.append("[")
        yield
        self.setb(cond, 0)
        self.goto(cond)
        self.out.append("]")
