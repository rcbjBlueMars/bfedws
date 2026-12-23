# syntax=docker/dockerfile:1
#
# bfedws - everything (compiler, codegen, the HTTP server) builds and runs
# inside containers only. There is no host-side build path on purpose.

# ---- dev: full toolchain for compiling/codegen/testing --------------------
FROM debian:trixie-slim AS dev
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        gcc binutils libc6-dev python3 socat curl make ca-certificates \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /work

# ---- build: compile the generated Brainfuck server to a static binary -----
FROM dev AS build
COPY tools tools
COPY bf bf
RUN mkdir -p /out && python3 tools/bfc.py bf/httpd.bf -o /out/httpd && chmod +x /out/httpd

# ---- runtime: socat owns the socket? no -- the BF binary does its own ------
# syscalls, so it just runs. Non-root, no shell needed.
FROM debian:trixie-slim AS runtime
RUN useradd --system --uid 10001 --no-create-home bfedws
COPY --from=build /out/httpd /usr/local/bin/httpd
USER bfedws
EXPOSE 8080
ENTRYPOINT ["/usr/local/bin/httpd"]
