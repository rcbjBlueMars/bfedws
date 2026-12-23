# bfedws

An HTTP server whose request handling is written in **Brainfuck**.

Not "a Brainfuck program behind a socket helper" — the Brainfuck program opens
the socket, `bind`s it, `listen`s, `accept`s connections, `read`s the request,
parses the path, routes it, writes the response, and `close`s the connection.
`socket`, `bind`, `listen`, `accept`, `read`, `write`, `close`: all driven from
`+-<>[].,`.

```
$ curl http://127.0.0.1:8080/ping
pong
```

> [!WARNING]
> It is unwise to expose this to the internet. It is a joke. It binds to
> loopback, it has no timeouts, no concurrency, no request-size limits, and its
> entire HTTP stack is Brainfuck. Keep it on localhost.

## How does Brainfuck make syscalls?

Standard Brainfuck only has `.` (write a byte) and `,` (read a byte) for I/O, so
on its own it can't touch a socket. We don't add new instructions. Instead, the
compiler (`tools/bfc.py`) gives the tape a tiny, ordinary **syscall FFI**:

- A block of cells just to the **left** of cell 0 is a *syscall control block*.
  A normal Brainfuck program never goes there, so stock programs run unchanged.
- Each 64-bit register (`rax`, `rdi`, `rsi`, `rdx`, `r10`, `r8`, `r9`) is mapped
  to 8 consecutive cells, little-endian — so the compiler loads one with a
  single `mov`.
- Running `.` while the data pointer sits on the single *trigger* cell executes a
  real `syscall` with those register values, instead of writing a byte. The
  return value lands back in the `rax` cells.
- A `DEREF` bitfield marks which argument registers hold a **tape offset** rather
  than a literal; the runtime adds the tape's base address before the syscall, so
  Brainfuck can pass buffer pointers without doing 64-bit pointer arithmetic.

That's the whole trick. There is **no memory corruption, no shellcode, no
executable stack** — the emitted binary just runs the `syscall` instruction with
values it read out of the tape, the same way any compiled program does. The
output is a static, no-libc x86-64 Linux executable.

## The server is generated Brainfuck

Writing ~1 MB of `+-<>[].,` by hand would be a different kind of joke. So the
server is emitted by a small macro-assembler, `tools/bfasm.py`, from
`tools/gen_httpd.py`. The generated program is committed as
[`bf/httpd.bf`](bf/httpd.bf) and is exactly what the compiler builds — the repo
contains real Brainfuck, not a stand-in. Regenerate it with `make gen`.

**Want to see what it's doing?** There's a step-by-step annotated walkthrough —
pairing each phase with plain English, pseudo-code, and the real Brainfuck it
emits — in [`docs/httpd.annotated.md`](docs/httpd.annotated.md) (and a styled
[`docs/httpd.annotated.html`](docs/httpd.annotated.html) for browsers). Both are
generated from the server's own source by `make annotate`, so they can't drift.

## Routes

| Path       | Response                                             |
|------------|------------------------------------------------------|
| `/`        | an HTML page                                         |
| `/ping`    | `pong`                                               |
| `/hello`   | `hello from brainfuck`                               |
| *anything else* | a real `404 Not Found`                          |

Routing is exact-match on the request path up to the first space, decided in
Brainfuck. Query strings and trailing junk don't match, so `/ping?x=1` is a 404.

## Build and run — containers only

There is no host build path on purpose; everything runs in Docker.

```sh
make image     # build the dev image (toolchain)
make gen       # regenerate bf/httpd.bf from the macro-assembler
make build     # compile bf/httpd.bf -> build/httpd (static binary)
make test      # full containerized smoke tests (curl over a container network)
make up        # run the server on 127.0.0.1:8080 via docker compose
make down      # stop it
```

## Limitations / honesty

- HTTP/1.0, one request per connection, one connection at a time.
- Assumes a `GET ` request line; other methods fall through to 404.
- Like any Brainfuck interpreter/compiler, the data pointer is not bounds-checked
  (`<`/`>` off the ends of the tape are undefined behaviour). The generated server
  stays in bounds; this is a toy, not a sandbox.
- It is a joke. See the warning above.

## License

MIT. See [LICENSE](LICENSE).
