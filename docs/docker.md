# Running in Docker

```bash
docker run --rm -p 127.0.0.1:8080:8080 ghcr.io/cvandijck/protomantis
```

The same image is on Docker Hub, as `christophevd/protomantis`. Its `:main` tag follows the `main` branch: it is rebuilt after every merge, and `docker pull` gets the newest one.

Open <http://localhost:8080>. The image needs no internet access. For your own changes, build it with `make build-docker` and start it with `make run-docker`.

## Sessions

Every browser tab gets a ProtoMantis process of its own, so people don't edit each other's graphs. Reloading the page starts a new session, which goes on with the graph that the browser kept. Save a graph to use it in another browser. A session ends five minutes after its tab closes. One image serves at most 100 sessions at once.

## Your own components

Mount a folder with your `@component` files, and name it in the settings:

```bash
docker run --rm -p 127.0.0.1:8080:8080 \
  -v "$PWD/my_components:/components:ro" \
  -e PROTOMANTIS_COMPONENT_PATHS='["/components"]' \
  ghcr.io/cvandijck/protomantis
```

Other `PROTOMANTIS_*` settings work the same way, such as `PROTOMANTIS_DEFAULT_THEME=light`.

## On a server

There is no login: whoever reaches the port can use the app, and its VTK readers can open files in the container. Keep the port on `127.0.0.1`, as above, and put a reverse proxy with HTTPS and a login in front. It has to pass on websockets.

## When something is wrong

`docker logs` shows what every session logs. The full output of each one, with its errors, is in the container under `/home/app/run/logs`.

`make test-docker` opens the app from a built image in Chromium, in a container without internet access. The Docker workflow does the same on GitHub.
