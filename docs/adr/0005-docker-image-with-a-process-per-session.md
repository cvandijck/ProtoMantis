# ADR 0005: A Docker image with a process per browser session

- **Status:** Accepted
- **Date:** 2026-12-28
- **Deciders:** ProtoMantis developers
- **References:** `Dockerfile`, `docker/`, `docs/docker.md`, ADR 0003, [trame's deployment guide](https://kitware.github.io/trame/guide/deployment/)

## Context

One ProtoMantis process holds one graph (ADR 0003), so everyone who opens it edits the same one. The image also has to bring VTK's browser build, which the app otherwise downloads at its first start.

## Decision

- `wslink`'s launcher, which trame installs anyway, starts a `protomantis` process per browser session. Apache serves the page and passes each websocket to its process. `docker/launcher.py` starts the launcher with a list of sessions that is replaced in one step, as Apache sometimes read wslink's own while it was half written (added 2026-12-31).
- The image is Ubuntu 24.04 with its own Python 3.12, `libx11-6`, which VTK crashes without, and VTK's 32-bit browser build. Everything in it runs as an unprivileged user.
- A test opens the app from the image in a browser, while the container can't reach the internet. A release pushes that same image to GitHub's registry, which needs no other account, and to Docker Hub, Docker's default registry and where many people look for images (added 2026-12-29). For staging, every merge to `main` pushes its image to Docker Hub as `:main`; a tag per commit would pile up.
- Base images come from GitHub's registry and Docker Hub. The workflows log in to Docker Hub, which limits downloads without a login. Until 2026-12-30 Ubuntu came from Amazon's registry, which refused it ("Data limit exceeded") in several builds.

## Consequences

- A session is a process of about 230 MB, part of it shared with the others, and starts in one or two seconds. Reloading the page starts a new process, which gets the graph back from the browser (ADR 0003).
- The image has no login, and a session can read the container's files: a public server needs a proxy with a login in front.
- `linux/amd64` only.
- Docker Hub needs an account and a token among the repository's secrets; a release fails when the token has expired.

## Alternatives considered

| Alternative | Why not |
| --- | --- |
| Many graphs in one process | The app's state is one per trame server; a slow graph would hold up everyone. |
| Kitware's trame images | They bring the same parts on an older Ubuntu, and are not rebuilt on a schedule. |
| Docker Hub only | Limits downloads without a login, which GitHub's registry does not. |
