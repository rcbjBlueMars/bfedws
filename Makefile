# bfedws - build and run ONLY in containers. No host-side build path.
.POSIX:
.PHONY: image gen annotate build test up down clean

DEV_IMAGE = bfedws-dev
RUN = docker run --rm --network none -v "$$PWD":/work -w /work $(DEV_IMAGE)

# Build the dev image (toolchain: gcc/binutils/python3/socat/curl).
image:
	docker build --target dev -t $(DEV_IMAGE) .

# Regenerate the committed Brainfuck server from the macro-assembler.
gen: image
	$(RUN) sh -c 'python3 tools/gen_httpd.py > bf/httpd.bf'
	@echo "bf/httpd.bf: $$(wc -c < bf/httpd.bf) bytes of Brainfuck"

# Render the annotated walkthrough (HTML for browsers, Markdown for GitHub).
annotate: image
	$(RUN) sh -c 'mkdir -p docs && \
	  python3 tools/annotate.py --format html > docs/httpd.annotated.html && \
	  python3 tools/annotate.py --format md   > docs/httpd.annotated.md'
	@echo "docs/httpd.annotated.html: $$(wc -c < docs/httpd.annotated.html) bytes"
	@echo "docs/httpd.annotated.md:   $$(wc -c < docs/httpd.annotated.md) bytes"

# Compile the committed Brainfuck to a static binary (inside a container).
build: image
	$(RUN) python3 tools/bfc.py bf/httpd.bf -o /work/build/httpd

# Run the full containerized smoke tests.
test: image
	sh test/run_tests.sh

# Run the server (loopback :8080 only) via compose.
up:
	docker compose up --build

down:
	docker compose down

clean:
	rm -rf build
	docker rm -f bfedws bfedws-test >/dev/null 2>&1 || true
