FROM debian:bookworm-slim
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends systemd ca-certificates && test ! -d /usr/lib/python3/dist-packages/aiohttp
