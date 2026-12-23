#!/bin/sh
# Smoke tests for bfedws. Runs ENTIRELY in containers:
#   - builds the runtime image (compiles bf/httpd.bf -> static binary)
#   - starts it on an isolated container network
#   - curls it from a second (dev) container sharing the server's netns
#
# Usage: test/run_tests.sh   (run from the repo root; needs docker + the
# bfedws-dev image, which `make image` builds)
set -eu

fail() { echo "FAIL: $*" >&2; exit 1; }

echo "== building runtime image =="
docker build -t bfedws --target runtime . >/dev/null

echo "== starting server container =="
docker rm -f bfedws-test >/dev/null 2>&1 || true
docker run -d --rm --name bfedws-test bfedws >/dev/null
trap 'docker rm -f bfedws-test >/dev/null 2>&1 || true' EXIT
sleep 1

# curl runs in a dev container sharing the server container's network namespace,
# so 127.0.0.1:8080 reaches the server without publishing any host port.
req() { docker run --rm --network "container:bfedws-test" bfedws-dev \
          curl -s "$@"; }

echo "== GET / =="
req -i http://127.0.0.1:8080/ | grep -q "200 OK"            || fail "/ status"
req http://127.0.0.1:8080/   | grep -q "Brainfuck"          || fail "/ body"

echo "== GET /ping =="
req http://127.0.0.1:8080/ping  | grep -qx "pong"           || fail "/ping body"

echo "== GET /hello =="
req http://127.0.0.1:8080/hello | grep -q "hello from brainfuck" || fail "/hello body"

echo "== GET /nope -> 404 =="
req -i http://127.0.0.1:8080/nope | grep -q "404 Not Found"  || fail "/nope status"

echo "== GET /ping?x=1 -> 404 (exact-match routing) =="
req -i "http://127.0.0.1:8080/ping?x=1" | grep -q "404 Not Found" || fail "query 404"

echo
echo "ALL TESTS PASSED"
