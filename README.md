# NetPulse

Detects network glitches across a large organisation and shows them on a live dashboard, with optional Slack alerts.
Zero third-party dependencies (Python 3.8+ standard library only).

## Run without scanning anything (safe modes)
These modes use **fictional data only**. They make no network connections, run no `ping`, and read nothing from your machine.
The engine refuses real checks in these modes, and the test suite verifies it by blocking all sockets and subprocesses.
Slack alerts are also off in these modes unless you pass `--notify`.

| command | what you get |
|---|---|
| `python -m netpulse --dataset datasets/acme_corp.csv` | Replays a fictional 29-device company with 10 scripted incidents (ISP outage that also slows branch VPNs, DB latency, packet loss, flapping Wi-Fi...). Loops forever. |
| `python -m netpulse --sim-env datasets/my_environment.example.json` | Simulates **your own** fictional network from a JSON device list, with random incidents and "Simulate" buttons in the UI. |
| `python -m netpulse --demo` | Built-in 22-device simulated network. |

### Make your own dataset
Edit `DEVICES` and `INCIDENTS` in `tools/generate_dataset.py`, then:
```bash
python tools/generate_dataset.py --seed 7 --ticks 1200 --out datasets/my_company
python -m netpulse --dataset datasets/my_company.csv --interval 1
```
Dataset format (CSV): `tick,target,group,ok,latency_ms` - one row per device per tick; `ok` is 1/0, `latency_ms` is empty on failure.
You can also export real monitoring history into this format and replay it.
The generator also writes `*_incidents.json` (ground truth), and `tests/test_dataset.py` checks that the detector finds every scripted incident with no false alarms.

## Try it in 10 seconds (demo mode)
```bash
python -m netpulse --demo
# open http://localhost:8080
```
Demo mode simulates a 22-device enterprise network (HQ, data center, branches, cloud, WAN) and injects random incidents.
Select any tile and use the **Simulate** buttons to trigger an outage, latency spike, packet loss or flapping yourself.

## Monitor your real network (this DOES send pings/connections to the hosts you list)
```bash
cp config.example.json config.json      # list your devices/services
export SLACK_WEBHOOK_URL="https://hooks.slack.com/services/..."   # optional
python -m netpulse --config config.json --host 0.0.0.0 --port 8080
```

### Check types
| type | fields | catches |
|---|---|---|
| `ping` | `host` | unreachable hosts, latency |
| `tcp` | `host`, `port` | closed ports, firewalls, service down |
| `http` | `url`, `expected_status` | service errors, slow responses |
| `dns` | `host` | resolver failures |
| `ssl_expiry` | `host`, `warn_days` | certificates about to expire |

Give each target a `group` (site, team or segment) and the dashboard groups and filters by it.

## How glitch detection works
| Glitch | Rule | Severity |
|---|---|---|
| Outage | 3 consecutive failed checks | critical |
| Packet loss | 3+ of the last 10 checks failed | warning |
| Flapping | state toggled 7+ times in the last 10 checks | warning |
| Latency spike | latency > max(2.5x, +40 ms) of the learned baseline | warning |

The baseline is a moving average learned per target, so a 1 ms switch and a 200 ms intercontinental VPN are each judged against their own normal.
Thresholds require several samples, so a single dropped packet does not raise an alert. Each glitch is opened once, then resolved with its duration.
Tune thresholds in `netpulse/detector.py`.

## Slack
Set `SLACK_WEBHOOK_URL` (or `slack.webhook_url` in config). A message is sent when a glitch opens and when it resolves.

## HTTP API
| endpoint | description |
|---|---|
| `GET /` | dashboard |
| `GET /api/state` | full snapshot: summary, per-target status/history, recent events |
| `GET /api/events?limit=200` | glitch history |
| `GET /healthz` | liveness probe |
| `POST /api/inject` | demo mode only: `{"target","kind","duration"}` |

## Docker
```bash
docker build -t netpulse .
docker run -p 8080:8080 netpulse                                   # demo
docker run -p 8080:8080 -v $PWD/config.json:/app/config.json netpulse --config /app/config.json --host 0.0.0.0
```

## Tests
```bash
python -m unittest discover -s tests -v
```

## Architecture
```
checks (ping/tcp/http/dns/ssl) --> Engine --> Detector (per target) --> events --> SQLite
        simulator (demo)             |                                     |--> Slack notifier
                                     +--> /api/state --> dashboard (index.html)
```

## Security notes
The dashboard has no authentication. Bind to `127.0.0.1` (the default) or put it behind your SSO / reverse proxy before exposing it.
Keep webhook URLs in environment variables, never in git (`config.json` is git-ignored).

## Roadmap
Auth, per-team Slack channels, maintenance windows, SNMP / traceroute checks, Prometheus export, PagerDuty escalation.

## License
MIT
