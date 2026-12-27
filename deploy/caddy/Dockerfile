# syntax=docker/dockerfile:1

FROM golang:1.27.5-alpine3.25@sha256:8a75a689dd0c842764e6df05ff6d8a06fd2c2824f3668352f747bef28e6b39fa AS builder

ENV CGO_ENABLED=0 \
    GOTOOLCHAIN=local

WORKDIR /build

COPY caddy/go.mod caddy/go.sum ./

RUN sha256sum go.mod go.sum > /tmp/go-inputs.sha256 \
    && mkdir -p /out \
    && go build \
        -mod=readonly \
        -trimpath \
        -tags=nobadger,nomysql,nopgx \
        -o /out/caddy \
        github.com/caddyserver/caddy/v2/cmd/caddy \
    && go mod verify \
    && sha256sum -c /tmp/go-inputs.sha256

FROM alpine:3.25@sha256:deacde40308b959536d03736c06b3d40e090189155a25fe244ec5c606cf9dc2e AS runtime

RUN apk upgrade --no-cache \
    && apk add --no-cache \
        ca-certificates \
        curl \
        libcap \
        mailcap

COPY --from=builder /out/caddy /usr/bin/caddy

COPY Caddyfile.local /etc/caddy/Caddyfile

RUN mkdir -p /config/caddy /data/caddy /srv \
    && chmod 1777 /config/caddy /data/caddy \
    && setcap cap_net_bind_service=+p /usr/bin/caddy

ENV XDG_CONFIG_HOME=/config \
    XDG_DATA_HOME=/data

WORKDIR /srv

EXPOSE 80 443 443/udp 8080

CMD ["caddy", "run", "--config", "/etc/caddy/Caddyfile", "--adapter", "caddyfile"]