#!/usr/bin/env python3
"""
bfc - compile Brainfuck to a static x86-64 Linux executable (no libc).

Standard 8-instruction Brainfuck, with ONE extra, fully ordinary convention
layered on top: a block of tape cells just to the LEFT of cell 0 is a
"syscall control block". A normal program never visits those cells, so stock
Brainfuck runs unchanged. A program that DOES want to make a Linux syscall
fills in the register cells, moves the data pointer onto the trigger cell, and
runs `.`  -- the one command whose meaning we overload, and only at that single
address. Everything else is a textbook BF-to-asm compiler.

This is a syscall FFI, nothing more: the emitted binary just executes the
`syscall` instruction with register values it read out of the tape. No memory
corruption, no shellcode, no executable stack.

Control block (byte offsets relative to cell 0; each register is 8 cells,
little-endian, so the compiler loads it with a single qword move):

    RAX  cells -8  .. -1     syscall number in, return value out
    RDI  cells -16 .. -9     arg1
    RSI  cells -24 .. -17    arg2
    RDX  cells -32 .. -25    arg3
    R10  cells -40 .. -33    arg4
    R8   cells -48 .. -41    arg5
    R9   cells -56 .. -49    arg6
    DEREF cell -57           bitfield: if bit set, the matching arg register
                             (bit0=RDI,1=RSI,2=RDX,3=R10,4=R8,5=R9) is treated
                             as a TAPE OFFSET and the tape base is added before
                             the syscall, so Brainfuck can pass buffer pointers
                             without doing 64-bit pointer math. Cleared by the
                             runtime after each syscall.
    TRIG  cell -58           running `.` while the data pointer is here fires
                             the syscall instead of writing a byte.

Usage: bfc.py INPUT.bf -o OUTPUT   (requires gcc + binutils)
"""
import argparse, os, subprocess, sys, tempfile

TAPE_BYTES = 1 << 20          # 1 MiB tape
ORIGIN     = 1 << 16          # cell 0 lives here; room on both sides

# control-block offsets (bytes from cell 0)
RAX_OFF, RDI_OFF, RSI_OFF, RDX_OFF = -8, -16, -24, -32
R10_OFF, R8_OFF, R9_OFF            = -40, -48, -56
DEREF_OFF, TRIG_OFF                = -57, -58

HEADER = r"""
.intel_syntax noprefix
.section .bss
    .lcomm tape, {TAPE_BYTES}
.section .text
.global _start
_start:
    lea r12, [tape + {ORIGIN}]        # r12 = data pointer, starts at cell 0
""".lstrip("\n")

# emitted once per `.` : decide trigger vs ordinary write
def emit_output(n):
    trig = f"tape + {ORIGIN} + ({TRIG_OFF})"
    return f"""
    lea rax, [{trig}]
    cmp r12, rax
    je  .Lsys{n}
    mov rax, 1                         # write(1, p, 1)
    mov rdi, 1
    mov rsi, r12
    mov rdx, 1
    syscall
    jmp .Lout{n}
.Lsys{n}:
{emit_syscall(n)}
.Lout{n}:
"""

def emit_syscall(n):
    o = lambda off: f"tape + {ORIGIN} + ({off})"
    lines = []
    # load pointer-capable args first; apply tape-base deref per DEREF bitfield
    lines.append(f"    lea r11, [tape + {ORIGIN}]")   # r11 = cell 0 absolute
    lines.append(f"    mov rdi, [{o(RDI_OFF)}]")
    lines.append(f"    mov rsi, [{o(RSI_OFF)}]")
    lines.append(f"    mov rdx, [{o(RDX_OFF)}]")
    lines.append(f"    mov r10, [{o(R10_OFF)}]")
    lines.append(f"    mov r8,  [{o(R8_OFF)}]")
    lines.append(f"    mov r9,  [{o(R9_OFF)}]")
    lines.append(f"    movzx eax, byte ptr [{o(DEREF_OFF)}]")
    for bit, reg in enumerate(["rdi", "rsi", "rdx", "r10", "r8", "r9"]):
        lines.append(f"    test al, {1 << bit}")
        lines.append(f"    jz 1f")
        lines.append(f"    add {reg}, r11")
        lines.append(f"1:")
    lines.append(f"    mov byte ptr [{o(DEREF_OFF)}], 0")   # clear deref flags
    lines.append(f"    mov rax, [{o(RAX_OFF)}]")            # syscall number
    lines.append(f"    syscall")
    lines.append(f"    mov [{o(RAX_OFF)}], rax")            # store return value
    return "\n".join(lines)

def compile_bf(src):
    out = [HEADER.format(TAPE_BYTES=TAPE_BYTES, ORIGIN=ORIGIN)]
    loops = []
    nlab = [0]
    i, n = 0, len(src)
    while i < n:
        c = src[i]
        if c in "+-<>":
            j = i
            while j < n and src[j] == c:
                j += 1
            k = j - i
            if c == '+':  out.append(f"    add byte ptr [r12], {k & 0xff}")
            elif c == '-': out.append(f"    sub byte ptr [r12], {k & 0xff}")
            elif c == '>': out.append(f"    add r12, {k}")
            else:          out.append(f"    sub r12, {k}")
            i = j
            continue
        if c == '.':
            out.append(emit_output(nlab[0])); nlab[0] += 1
        elif c == ',':
            out.append("    xor rax, rax\n    xor rdi, rdi\n"
                       "    mov rsi, r12\n    mov rdx, 1\n    syscall")  # read(0,p,1)
        elif c == '[':
            lab = nlab[0]; nlab[0] += 1; loops.append(lab)
            out.append(f".Lo{lab}:\n    cmp byte ptr [r12], 0\n    je .Lc{lab}")
        elif c == ']':
            if not loops:
                sys.exit("bfc: unmatched ]")
            lab = loops.pop()
            out.append(f"    cmp byte ptr [r12], 0\n    jne .Lo{lab}\n.Lc{lab}:")
        i += 1
    if loops:
        sys.exit("bfc: unmatched [")
    out.append("    mov rax, 60\n    xor rdi, rdi\n    syscall")  # exit(0)
    return "\n".join(out) + "\n"

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input")
    ap.add_argument("-o", "--output", required=True)
    ap.add_argument("-S", "--asm-only", action="store_true", help="emit .s and stop")
    ap.add_argument("--keep", action="store_true", help="keep the .s file next to output")
    args = ap.parse_args()
    with open(args.input) as f:
        asm = compile_bf(f.read())
    if args.asm_only:
        with open(args.output, "w") as f:
            f.write(asm)
        return
    with tempfile.TemporaryDirectory() as d:
        sp = os.path.join(d, "out.s")
        with open(sp, "w") as f:
            f.write(asm)
        if args.keep:
            with open(args.output + ".s", "w") as f:
                f.write(asm)
        subprocess.run(["gcc", "-nostdlib", "-static", "-no-pie", sp,
                        "-o", args.output], check=True)

if __name__ == "__main__":
    main()
