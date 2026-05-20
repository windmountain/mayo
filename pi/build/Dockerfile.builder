FROM ubuntu:24.04
RUN apt-get update && apt-get install -y \
    kpartx \
    parted \
    mount \
    util-linux \
    xz-utils \
    && rm -rf /var/lib/apt/lists/*
