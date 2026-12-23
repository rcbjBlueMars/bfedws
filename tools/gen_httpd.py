#!/usr/bin/env python3
"""
Generate bf/httpd.bf: an HTTP server written in Brainfuck (via bfasm), driving
Linux syscalls through the memory-mapped control block that bfc.py understands.

  socket -> bind -> listen -> for(;;) { accept; read; parse path; route; close }

Request parsing assumes a "GET " request (path begins at byte 4 of the request),
which is what browsers and curl send; anything else falls through to 404.
Routing is exact-match on the path up to the first space, so query strings and
trailing junk simply don't match (and get a 404). The response for each route is
a fixed byte string; the parsing, matching and 404 decision all run in Brainfuck.

build() returns the BF object (with annotation marks) so tools/annotate.py can
render a walkthrough; run as a script it just prints the Brainfuck.
"""
import sys
sys.path.insert(0, "tools")
from bfasm import BF

# --- Linux x86-64 syscall numbers ---
SYS_read, SYS_write, SYS_close = 0, 1, 3
SYS_socket, SYS_accept, SYS_bind, SYS_listen = 41, 43, 49, 50

PORT = 8080
AF_INET, SOCK_STREAM = 2, 1
PATH_MAX = 16

# --- tape layout (positive cells the program owns) ---
SADDR   = 0        # sockaddr_in, 16 bytes
TMP     = 20       # scratch for copy()
ONE     = 24       # held at 1 for the infinite accept loop
LISTFD  = 32       # saved listening socket fd (8 cells)
CONNFD  = 40       # saved accepted connection fd (8 cells)
REQ     = 64       # request read buffer
REQ_CAP = 2048
RESP    = REQ + REQ_CAP      # response bytes (rebuilt per route)
PATH    = 4096               # parsed request path (PATH_MAX cells)
# single-byte temporaries
T1, T2, SEEN, MATCH, MATCHED, NM = 5000, 5001, 5002, 5003, 5004, 5005


def sockaddr_in(port):
    return bytes([
        AF_INET & 0xff, (AF_INET >> 8) & 0xff,   # sin_family (LE)
        (port >> 8) & 0xff, port & 0xff,          # sin_port (network/BE order)
        0, 0, 0, 0,                               # sin_addr = 0.0.0.0
        0, 0, 0, 0, 0, 0, 0, 0,                   # sin_zero
    ])


def http(body, ctype=b"text/plain; charset=utf-8", status=b"200 OK"):
    return (b"HTTP/1.0 " + status + b"\r\n"
            b"Content-Type: " + ctype + b"\r\n"
            b"Connection: close\r\n"
            b"Content-Length: " + str(len(body)).encode() + b"\r\n"
            b"\r\n" + body)


ROUTES = [
    (b"/",       http(b"<!doctype html><title>bfedws</title>"
                      b"<h1>It's a web server. In Brainfuck.</h1>"
                      b"<p>Every byte of this response was routed by "
                      b"<code>+-&lt;&gt;[].,</code>.</p>"
                      b"<ul><li><a href=/ping>/ping</a></li>"
                      b"<li><a href=/hello>/hello</a></li></ul>\n",
                      ctype=b"text/html; charset=utf-8")),
    (b"/ping",   http(b"pong\n")),
    (b"/hello",  http(b"hello from brainfuck\n")),
]
NOT_FOUND = http(b"404 not found\n", status=b"404 Not Found")


def send(b, data):
    """write(connfd, data, len) with data staged into the RESP region."""
    b.set_bytes(RESP, data)
    b.set_reg("rax", SYS_write)
    b.load_reg_from("rdi", CONNFD, TMP)
    b.set_ptr("rsi", RESP)
    b.set_reg("rdx", len(data))
    b.syscall()


def build():
    b = BF()

    b.mark("Open a TCP socket",
           "Fill the syscall control block (left of cell 0) and fire socket(). "
           "The returned fd lands in the rax cells; copy it to the LISTFD scratch "
           "region so later syscalls can reuse it.",
           "listfd = socket(AF_INET=2, SOCK_STREAM=1, 0)")
    b.set_reg("rax", SYS_socket)
    b.set_reg("rdi", AF_INET)
    b.set_reg("rsi", SOCK_STREAM)
    b.set_reg("rdx", 0)
    b.syscall()
    b.save_ret(LISTFD, TMP)

    b.mark("Bind to 0.0.0.0:%d" % PORT,
           "Write a 16-byte sockaddr_in into the tape (family, port in network "
           "byte order, address). rsi is a POINTER arg: we store the tape offset "
           "and set its DEREF bit so the runtime adds the tape base.",
           "bind(listfd, &sockaddr_in{AF_INET, htons(%d), 0.0.0.0}, 16)" % PORT)
    b.set_bytes(SADDR, sockaddr_in(PORT))
    b.set_reg("rax", SYS_bind)
    b.load_reg_from("rdi", LISTFD, TMP)
    b.set_ptr("rsi", SADDR)
    b.set_reg("rdx", 16)
    b.syscall()

    b.mark("Listen",
           "Mark the socket passive with a backlog of 16.",
           "listen(listfd, 16)")
    b.set_reg("rax", SYS_listen)
    b.load_reg_from("rdi", LISTFD, TMP)
    b.set_reg("rsi", 16)
    b.syscall()

    b.mark("for(;;) — the accept loop",
           "Hold a cell at 1 and loop on it forever. The body never clears it, so "
           "`[ ... ]` runs until the process is killed. One connection at a time.",
           "ONE = 1; while (ONE) { ... }")
    b.setb(ONE, 1)
    b.goto(ONE); b.out.append("[")

    b.mark("accept a connection",
           "Block until a client connects. The connection fd comes back in rax; "
           "save it to CONNFD for the read/write/close below.",
           "connfd = accept(listfd, NULL, NULL)")
    b.set_reg("rax", SYS_accept)
    b.load_reg_from("rdi", LISTFD, TMP)
    b.set_reg("rsi", 0)
    b.set_reg("rdx", 0)
    b.syscall()
    b.save_ret(CONNFD, TMP)

    b.mark("read the request",
           "Read up to 2048 bytes of the HTTP request into the REQ buffer. We "
           "only care about the request line; the rest is ignored.",
           "read(connfd, REQ, 2048)")
    b.set_reg("rax", SYS_read)
    b.load_reg_from("rdi", CONNFD, TMP)
    b.set_ptr("rsi", REQ)
    b.set_reg("rdx", REQ_CAP)
    b.syscall()

    b.mark("Parse: copy the path bytes",
           "Assuming a \"GET \" request, the path starts at REQ+4. Copy 16 bytes "
           "from there into the PATH buffer. (Shown once; emitted for i = 0..15.)",
           "for i in 0..15: PATH[i] = REQ[4+i]")
    for i in range(PATH_MAX):
        b.mark("Parse: copy the path bytes")  # grouped with the labelled one above
        b.copy(REQ + 4 + i, PATH + i, T1)

    b.mark("Parse: truncate at the first space",
           "Walk PATH left-to-right. Once a space (0x20) or NUL is seen, zero that "
           "cell and every cell after it, leaving just the path, zero-padded. "
           "(Shown once; emitted for i = 0..15.)",
           "seen=0; for i: if PATH[i] in (' ', 0): seen=1; if seen: PATH[i]=0")
    b.setb(SEEN, 0)
    for i in range(PATH_MAX):
        b.mark("Parse: truncate at the first space")
        b.eq_const(PATH + i, 32, MATCH, T1, T2)
        b.or_into(SEEN, MATCH, T1, T2)
        b.eq_const(PATH + i, 0, MATCH, T1, T2)
        b.or_into(SEEN, MATCH, T1, T2)
        b.copy(SEEN, MATCH, T1)
        with b.if_nonzero(MATCH):
            b.setb(PATH + i, 0)

    b.mark("Route: reset the match flag",
           "MATCHED tracks whether any route matched, for the 404 decision.",
           "matched = 0")
    b.setb(MATCHED, 0)

    for name, resp in ROUTES:
        padded = name + bytes(PATH_MAX - len(name))
        label = "Route: compare path against %r" % name.decode()
        b.mark(label,
               "Assume a match, then compare PATH to this route byte-by-byte; any "
               "differing byte clears MATCH. Exact match only, so query strings and "
               "trailing junk fall through. (Compare loop shown once; i = 0..15.)",
               "match=1; for i: if PATH[i]!=%r[i]: match=0" % name.decode())
        b.setb(MATCH, 1)
        for i in range(PATH_MAX):
            b.mark(label)
            b.copy(PATH + i, T1, T2)
            b.add(T1, -padded[i])
            with b.if_nonzero(T1):
                b.setb(MATCH, 0)
        b.mark("Route: if it matched, send the response for %r" % name.decode(),
               "OR the result into MATCHED, then (if MATCH) stage the full HTTP "
               "response bytes into RESP and write() them to the connection.",
               "matched |= match; if match: write(connfd, resp, len)")
        b.or_into(MATCHED, MATCH, T1, T2)
        with b.if_nonzero(MATCH):
            send(b, resp)

    b.mark("404 if nothing matched",
           "NM = (matched == 0). If so, send the 404 response.",
           "if (!matched) write(connfd, NOT_FOUND, len)")
    b.setb(NM, 1)
    b.copy(MATCHED, T1, T2)
    with b.if_nonzero(T1):
        b.setb(NM, 0)
    with b.if_nonzero(NM):
        send(b, NOT_FOUND)

    b.mark("close the connection",
           "Close the client fd and fall off the end of the loop body; ONE is "
           "still 1, so `]` jumps back to accept().",
           "close(connfd)")
    b.set_reg("rax", SYS_close)
    b.load_reg_from("rdi", CONNFD, TMP)
    b.syscall()

    b.goto(ONE); b.out.append("]")
    return b


def main():
    sys.stdout.write(build().code())


if __name__ == "__main__":
    main()
