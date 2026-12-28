# ProtoMantis for several people at once. Apache serves the page, and wslink's launcher starts a
# `protomantis` process per browser session, as one process shares its graph between all browsers.
# ADR 0005 has the reasoning, docs/docker.md how to run it.
#
# The layers go from what changes least to what changes most. Dependabot bumps the images. They come
# from registries that don't limit anonymous downloads as Docker Hub does.
FROM ghcr.io/astral-sh/uv:0.14.0@sha256:63f073253f2826c7776cfd6072c08003422c4ada0ed87c7edc734ad2358f2c7f AS uv

FROM public.ecr.aws/docker/library/ubuntu:24.04@sha256:541f4bc68ba6724c7bbf055e3f8e9fd1be134f690a5521a22e7904249ed82f09

# The server never draws, but VTK's render window still needs libX11.
RUN apt-get update \
    && DEBIAN_FRONTEND=noninteractive apt-get upgrade -y \
    && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
        apache2 ca-certificates curl libx11-6 python3.12 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_NO_DEV=1 \
    UV_PYTHON=/usr/bin/python3.12 \
    PATH="/app/.venv/bin:$PATH"

# Dependencies first, in their own layer: it is rebuilt only when uv.lock changes.
RUN --mount=from=uv,source=/uv,target=/usr/local/bin/uv \
    --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    uv sync --locked --no-install-project

# VTK's browser build, so that nothing is downloaded when a session starts, and the page: trame's
# client with the parts that its widgets need. The page gets two more copies of the build, which
# Apache serves from the package instead. There, only the 32-bit archive is real: the browser fetches
# nothing else, and trame-vtklocal only looks whether the other files exist.
RUN python -m trame_vtklocal.wasm download \
    && python -m trame.tools.www --client-type vue3 --output /app/www \
    && rm -r www/__trame_vtklocal_*/wasm* www/__trame_vtklocal_wasm \
    && find .venv/lib/python3.12/site-packages/trame_vtklocal/module/serve/wasm* -type f \
        ! -path '*/wasm32/*/vtk-wasm.tgz' -exec truncate --size 0 {} + \
    && sed -i 's#<title>.*</title>#<title>ProtoMantis</title>#' www/index.html

# The build context has no .git, so setuptools-scm takes the version from here
# (`make build-docker` passes the one from the git tags).
ARG VERSION=0.0.0+unknown
COPY . /app
RUN --mount=from=uv,source=/uv,target=/usr/local/bin/uv \
    --mount=type=cache,target=/root/.cache/uv \
    SETUPTOOLS_SCM_PRETEND_VERSION=${VERSION} uv sync --locked --no-editable

# Everything runs as an unprivileged user, which can only write to the home folder.
RUN useradd --create-home app
USER app

EXPOSE 8080

# Links the package on GitHub to the repository
LABEL org.opencontainers.image.source=https://github.com/cvandijck/protomantis

ENTRYPOINT ["/app/docker/start.sh"]

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --start-interval=1s \
    CMD curl --fail --silent --output /dev/null http://localhost:8080/ || exit 1
