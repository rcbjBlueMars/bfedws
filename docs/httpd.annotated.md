# bfedws, annotated

An HTTP server written in Brainfuck. This document is generated from the same source as [`bf/httpd.bf`](../bf/httpd.bf), so every Brainfuck snippet below is the real emitted code — regenerate it with `make annotate`.

| metric | value |
| --- | ---: |
| bytes of Brainfuck | 1,102,271 |
| BF instructions | 1,102,271 |
| annotated steps | 17 |
| distinct commands used | 8 |

> [!NOTE]
> Brainfuck has eight commands: `>` `<` move the data pointer, `+` `-` change the cell under it, `.` `,` do byte I/O, and `[` `]` loop while the current cell is non-zero. That is the entire language.

## The syscall control block

The compiler ([`tools/bfc.py`](../tools/bfc.py)) reserves the cells just left of cell 0 as a syscall FFI. Each 64-bit register is 8 little-endian cells, so one `mov` loads it. Running `.` while the data pointer is on the trigger cell fires a real `syscall` with those values. **No memory corruption, no shellcode** — just a compiled `syscall` instruction.

| register | cells (offset from cell 0) | meaning |
| --- | --- | --- |
| `rax` | `-8 … -1` | syscall number in, return value out |
| `rdi` | `-16 … -9` | arg 1 |
| `rsi` | `-24 … -17` | arg 2 |
| `rdx` | `-32 … -25` | arg 3 |
| `r10` | `-40 … -33` | arg 4 |
| `r8` | `-48 … -41` | arg 5 |
| `r9` | `-56 … -49` | arg 6 |
| `DEREF` | `-57` | bitfield: a set bit means that arg is a tape offset; the runtime adds the tape base. Cleared after each syscall. |
| `TRIG` | `-58` | `.` here fires the syscall instead of writing a byte. |

## The program, step by step

### 01. Open a TCP socket

Fill the syscall control block (left of cell 0) and fire socket(). The returned fd lands in the rax cells; copy it to the LISTFD scratch region so later syscalls can reuse it.

```text
listfd = socket(AF_INET=2, SOCK_STREAM=1, 0)
```

<details><summary>Brainfuck emitted — 2,125 instructions</summary>

```text
<<<<<<<<[-]+++++++++++++++++++++++++++++++++++++++++>[-]>[-]>[-]>[-]>[-]>[-]
>[-]<<<<<<<<<<<<<<<[-]++>[-]>[-]>[-]>[-]>[-]>[-]>[-]<<<<<<<<<<<<<<<[-]+>[-]>
[-]>[-]>[-]>[-]>[-]>[-]<<<<<<<<<<<<<<<[-]>[-]>[-]>[-]>[-]>[-]>[-]>[-]<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<.>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>
>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>[-]<<<<<<<<<<<<[-]<<<<<<<<<<<<<<<<<
<<<<<<<<<<<[->>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>+<<<<<<<<<<<<+<<<<<<<<<
<<<<<<<<<<<<<<<<<<<]>>>>>>>>>>>>>>>>>>>>>>>>>>>>[-<<<<<<<<<<<<<<<<<<<<<<<<<<
<<+>>>>>>>>>>>>>>>>>>>>>>>>>>>>]>>>>>>>>>>>>>[-]<<<<<<<<<<<<<[-]<<<<<<<<<<<<
<<<<<<<<<<<<<<<[->>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>+<<<<<<<<<<<<<+<<<<
<<<<<<<<<<<<<<<<<<<<<<<]>>>>>>>>>>>>
… 2,125 instructions in this step (wrapped for display)
```

</details>

### 02. Bind to 0.0.0.0:8080

Write a 16-byte sockaddr_in into the tape (family, port in network byte order, address). rsi is a POINTER arg: we store the tape offset and set its DEREF bit so the runtime adds the tape base.

```text
bind(listfd, &sockaddr_in{AF_INET, htons(8080), 0.0.0.0}, 16)
```

<details><summary>Brainfuck emitted — 2,437 instructions</summary>

```text
<<<<<<<<<<<<<<<<<<<<[-]++>[-]>[-]+++++++++++++++++++++++++++++++>[-]--------
----------------------------------------------------------------------------
---------------------------->[-]>[-]>[-]>[-]>[-]>[-]>[-]>[-]>[-]>[-]>[-]>[-]
<<<<<<<<<<<<<<<<<<<<<<<[-]+++++++++++++++++++++++++++++++++++++++++++++++++>
[-]>[-]>[-]>[-]>[-]>[-]>[-]<<<<<<<<<<<<<<<[-]>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>
>>>>>[-]>>>>>>>>>>>>[-<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<+>>>>>
>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>+>>>>>>>>>>>>]<<<<<<<<<<<<[->>>>>>>>>>>>+<<<<
<<<<<<<<]<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<[-]>>>>>>>>>>>>>>>>>>>>>>>>>>>>>
>>>>>>[-]>>>>>>>>>>>>>[-<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<+>>>
>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>+>>>
… 2,437 instructions in this step (wrapped for display)
```

</details>

### 03. Listen

Mark the socket passive with a backlog of 16.

```text
listen(listfd, 16)
```

<details><summary>Brainfuck emitted — 2,147 instructions</summary>

```text
>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>[-]+++++++++++++++++++++++
+++++++++++++++++++++++++++>[-]>[-]>[-]>[-]>[-]>[-]>[-]<<<<<<<<<<<<<<<[-]>>>
>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>[-]>>>>>>>>>>>>[-<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<+>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>+>>>>>>>>>>>>]<<<
<<<<<<<<<[->>>>>>>>>>>>+<<<<<<<<<<<<]<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<[-]>
>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>[-]>>>>>>>>>>>>>[-<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<+>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>+>>>>>>>>>>>>>]<
<<<<<<<<<<<<[->>>>>>>>>>>>>+<<<<<<<<<<<<<]<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
[-]>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>[-]>>>>>>>>>>>>>>[-<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<+>>>>>>>
… 2,147 instructions in this step (wrapped for display)
```

</details>

### 04. for(;;) — the accept loop

Hold a cell at 1 and loop on it forever. The body never clears it, so `[ ... ]` runs until the process is killed. One connection at a time.

```text
ONE = 1; while (ONE) { ... }
```

<details><summary>Brainfuck emitted — 87 instructions</summary>

```text
>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>
>>>>>>[-]+[
```

</details>

### 05. accept a connection

Block until a client connects. The connection fd comes back in rax; save it to CONNFD for the read/write/close below.

```text
connfd = accept(listfd, NULL, NULL)
```

<details><summary>Brainfuck emitted — 4,270 instructions</summary>

```text
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<[-]+++++++++++++++++++++++++++++++++++++++++
++>[-]>[-]>[-]>[-]>[-]>[-]>[-]<<<<<<<<<<<<<<<[-]>>>>>>>>>>>>>>>>>>>>>>>>>>>>
>>>>>>>>[-]>>>>>>>>>>>>[-<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<+>>
>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>+>>>>>>>>>>>>]<<<<<<<<<<<<[->>>>>>>>>>>>+<
<<<<<<<<<<<]<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<[-]>>>>>>>>>>>>>>>>>>>>>>>>>>
>>>>>>>>>[-]>>>>>>>>>>>>>[-<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<+
>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>+>>>>>>>>>>>>>]<<<<<<<<<<<<<[->>>>>>>>>>>
>>+<<<<<<<<<<<<<]<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<[-]>>>>>>>>>>>>>>>>>>>>>>
>>>>>>>>>>>>[-]>>>>>>>>>>>>>>[-<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<+>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>
… 4,270 instructions in this step (wrapped for display)
```

</details>

### 06. read the request

Read up to 2048 bytes of the HTTP request into the REQ buffer. We only care about the request line; the rest is ignored.

```text
read(connfd, REQ, 2048)
```

<details><summary>Brainfuck emitted — 2,605 instructions</summary>

```text
<<<<<<<<<<<<<<<<<<<<<<<<<<<<[-]>[-]>[-]>[-]>[-]>[-]>[-]>[-]<<<<<<<<<<<<<<<[-
]>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>[-]>>>>>>>>>>>>>>>>>>>>[-<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<+>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>
>>>+>>>>>>>>>>>>>>>>>>>>]<<<<<<<<<<<<<<<<<<<<[->>>>>>>>>>>>>>>>>>>>+<<<<<<<<
<<<<<<<<<<<<]<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<[-]>>>>>>>>>>>>>>>>>>>>>>>>>
>>>>>>>>>>[-]>>>>>>>>>>>>>>>>>>>>>[-<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<+>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>+>>>>>>>>>>>>>>>>>>>>>]<
<<<<<<<<<<<<<<<<<<<<[->>>>>>>>>>>>>>>>>>>>>+<<<<<<<<<<<<<<<<<<<<<]<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<[-]>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>[-]>>>>>>>>>>>>
>>>>>>>>>>[-<<<<<<<<<<<<<<<<<<<<<<<<
… 2,605 instructions in this step (wrapped for display)
```

</details>

### 07. Parse: copy the path bytes

_shown once · emitted ×16 (504,930 instructions across the loop)_

Assuming a "GET " request, the path starts at REQ+4. Copy 16 bytes from there into the PATH buffer. (Shown once; emitted for i = 0..15.)

```text
for i in 0..15: PATH[i] = REQ[4+i]
```

<details><summary>Brainfuck emitted — 34,665 instructions</summary>

```text
>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>
>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>
>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>
>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>
>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>
>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>
>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>
>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>
>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>
>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>
… 34,665 instructions in this step (wrapped for display)
```

</details>

### 08. Parse: truncate at the first space

_shown once · emitted ×16 (205,124 instructions across the loop)_

Walk PATH left-to-right. Once a space (0x20) or NUL is seen, zero that cell and every cell after it, leaving just the path, zero-padded. (Shown once; emitted for i = 0..15.)

```text
seen=0; for i: if PATH[i] in (' ', 0): seen=1; if seen: PATH[i]=0
```

<details><summary>Brainfuck emitted — 12,924 instructions</summary>

```text
<<[-]>[-]<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
… 12,924 instructions in this step (wrapped for display)
```

</details>

### 09. Route: reset the match flag

MATCHED tracks whether any route matched, for the 404 decision.

```text
matched = 0
```

<details><summary>Brainfuck emitted — 4 instructions</summary>

```text
>[-]
```

</details>

### 10. Route: compare path against '/'

_shown once · emitted ×16 (86,711 instructions across the loop)_

Assume a match, then compare PATH to this route byte-by-byte; any differing byte clears MATCH. Exact match only, so query strings and trailing junk fall through. (Compare loop shown once; i = 0..15.)

```text
match=1; for i: if PATH[i]!='/'[i]: match=0
```

<details><summary>Brainfuck emitted — 5,511 instructions</summary>

```text
<<<[-]>[-]<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
… 5,511 instructions in this step (wrapped for display)
```

</details>

### 11. Route: if it matched, send the response for '/'

OR the result into MATCHED, then (if MATCH) stage the full HTTP response bytes into RESP and write() them to the connection.

```text
matched |= match; if match: write(connfd, resp, len)
```

<details><summary>Brainfuck emitted — 41,952 instructions</summary>

```text
[-]>[-]>>[-<<<+>+>>]<<[->>+<<]<[[-]>>>>[-]+<<<<]>>>[<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
… 41,952 instructions in this step (wrapped for display)
```

</details>

### 12. Route: compare path against '/ping'

_shown once · emitted ×16 (87,140 instructions across the loop)_

Assume a match, then compare PATH to this route byte-by-byte; any differing byte clears MATCH. Exact match only, so query strings and trailing junk fall through. (Compare loop shown once; i = 0..15.)

```text
match=1; for i: if PATH[i]!='/ping'[i]: match=0
```

<details><summary>Brainfuck emitted — 5,567 instructions</summary>

```text
[-]>[-]<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
… 5,567 instructions in this step (wrapped for display)
```

</details>

### 13. Route: if it matched, send the response for '/ping'

OR the result into MATCHED, then (if MATCH) stage the full HTTP response bytes into RESP and write() them to the connection.

```text
matched |= match; if match: write(connfd, resp, len)
```

<details><summary>Brainfuck emitted — 21,600 instructions</summary>

```text
[-]>[-]>>[-<<<+>+>>]<<[->>+<<]<[[-]>>>>[-]+<<<<]>>>[<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
… 21,600 instructions in this step (wrapped for display)
```

</details>

### 14. Route: compare path against '/hello'

_shown once · emitted ×16 (87,242 instructions across the loop)_

Assume a match, then compare PATH to this route byte-by-byte; any differing byte clears MATCH. Exact match only, so query strings and trailing junk fall through. (Compare loop shown once; i = 0..15.)

```text
match=1; for i: if PATH[i]!='/hello'[i]: match=0
```

<details><summary>Brainfuck emitted — 5,559 instructions</summary>

```text
[-]>[-]<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
… 5,559 instructions in this step (wrapped for display)
```

</details>

### 15. Route: if it matched, send the response for '/hello'

OR the result into MATCHED, then (if MATCH) stage the full HTTP response bytes into RESP and write() them to the connection.

```text
matched |= match; if match: write(connfd, resp, len)
```

<details><summary>Brainfuck emitted — 23,293 instructions</summary>

```text
[-]>[-]>>[-<<<+>+>>]<<[->>+<<]<[[-]>>>>[-]+<<<<]>>>[<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
… 23,293 instructions in this step (wrapped for display)
```

</details>

### 16. 404 if nothing matched

NM = (matched == 0). If so, send the 404 response.

```text
if (!matched) write(connfd, NOT_FOUND, len)
```

<details><summary>Brainfuck emitted — 23,128 instructions</summary>

```text
>>[-]+<<<<<[-]>[-]>>>[-<<<<+>+>>>]<<<[->>>+<<<]<[>>>>>[-]<<<<<[-]]>>>>>[<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
… 23,128 instructions in this step (wrapped for display)
```

</details>

### 17. close the connection

Close the client fd and fall off the end of the loop body; ONE is still 1, so `]` jumps back to accept().

```text
close(connfd)
```

<details><summary>Brainfuck emitted — 7,476 instructions</summary>

```text
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<
… 7,476 instructions in this step (wrapped for display)
```

</details>

---

_Generated by [`tools/annotate.py`](../tools/annotate.py) from [`tools/gen_httpd.py`](../tools/gen_httpd.py)._