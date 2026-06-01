# tg-ws-vps

MTProto proxy for VPS: accepts Telegram MTProto clients on `0.0.0.0:<port>`
and sends the traffic to Telegram WebSocket endpoints like
`kws1.web.telegram.org`, `kws2.web.telegram.org`, and so on.

Terminal control panel: `tgws`

Created by soslaxx.

## Sources

The proxy core is adapted from:

- [Flowseal/tg-ws-proxy](https://github.com/Flowseal/tg-ws-proxy)
- [amurcanov/tg-ws-proxy-android](https://github.com/amurcanov/tg-ws-proxy-android)

## Install On VPS

Run these commands over SSH:

```sh
sudo apt-get update
sudo apt-get install -y git
git clone https://github.com/soslaxx/tg-ws-vps.git
cd tg-ws-vps
sudo ./install.sh
```

The installer asks for the public MTProto port, installs Python packages,
copies the project to `/var/tg-ws-vps`, creates the systemd service, enables
it, and installs `/usr/local/bin/tgws`.

## Control Panel

```sh
sudo tgws
```

Fast commands:

```sh
tgws status
tgws link
tgws logs
```

## Files

- config: `/var/tg-ws-vps/config.json`
- service: `/etc/systemd/system/tg-ws-vps.service`
- command: `/usr/local/bin/tgws`
- logs: `journalctl -u tg-ws-vps.service` and `/var/tg-ws-vps/logs/proxy.log`

## Settings

`host`

Listen address. Default is `0.0.0.0`, so the proxy accepts external
connections on the VPS.

`port`

Public MTProto port. The installer asks for it. Use a port opened in your VPS
firewall.

`secret`

32 hex characters used as the MTProto proxy secret. Generated automatically on
first install. Can be regenerated or replaced in `tgws`.

`dc_ip`

Direct Telegram DC mapping in `DC:IP` format. Default:
`2:149.154.167.220,4:149.154.167.220`.

`buf_kb`

Socket buffer size in kilobytes. Default is `256`.

`pool_size`

Number of warm WebSocket connections per DC. Default is `4`. Set `0` to
disable pooling.

`cfproxy_enabled`

Cloudflare proxy fallback switch. Default is `false`.

`cfproxy_user_domains`

Custom Cloudflare fallback base domains. Used only when `cfproxy_enabled` is
enabled.

`cfproxy_worker_domains`

Cloudflare Worker fallback domains. Empty by default.

`fake_tls_domain`

Optional Fake TLS SNI domain. Empty by default. Empty mode generates a `dd`
secret link; Fake TLS mode generates an `ee` secret link.

`proxy_protocol`

Accept PROXY protocol v1 before MTProto handshake. Default is `false`.

`verbose`

Enable debug logs. Default is `false`.

`log_file`

Rotating log file path. Default: `/var/tg-ws-vps/logs/proxy.log`.

`log_max_mb`

Max log file size before rotation. Default is `10`.

`log_backups`

Number of rotated log files to keep. Default is `3`.

## Service

```sh
sudo systemctl status tg-ws-vps.service
sudo systemctl restart tg-ws-vps.service
sudo journalctl -u tg-ws-vps.service -f
```
