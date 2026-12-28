# The package and its locked runtime dependencies, installed with uv; dev tools stay out.
# Dependabot bumps the uv version, and with it the Python patch release and Debian packages; the
# Python minor version is `requires-python`'s and stays.
FROM ghcr.io/astral-sh/uv:0.14.0-python3.12-trixie-slim

WORKDIR /app

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_NO_DEV=1

# Dependencies first, in their own layer: it is rebuilt only when uv.lock changes.
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    uv sync --locked --no-install-project

# The build context has no .git, so setuptools-scm takes the version from here
# (`make build-docker` passes the one from the git tags).
ARG VERSION=0.0.0+unknown
COPY . /app
RUN --mount=type=cache,target=/root/.cache/uv \
    SETUPTOOLS_SCM_PRETEND_VERSION=${VERSION} uv sync --locked --no-editable

ENV PATH="/app/.venv/bin:$PATH"

# Run as an unprivileged user, not root.
RUN useradd --create-home app
USER app

EXPOSE 8080

ENTRYPOINT ["protomantis"]
# From outside the container, only a server on all of its addresses can be reached.
CMD ["--host", "0.0.0.0", "--no-browser"]
