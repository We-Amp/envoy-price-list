# OpenTelemetry deferred-span restart data (SB): the raw records

The raw records of one pre-registered restart-paired run that measured the CPU price of the OpenTelemetry
tracer's deferred-span change in Envoy, the source of the dated note on the price list's OpenTelemetry row.
Asset of the release of tag `sb-otel-2026-11` of https://github.com/We-Amp/envoy-price-list: one archive
(`sb-otel-2026-11-data-otel-restart.tar.gz`). `SHA256SUMS` beside the archive holds its sha256. This file is
in the archive's directory.

## What the run measured

One run (`rs-otel`) in a measurement session on the bench box of the earlier waves (`bench-x86_64`: a 2016
two-socket x86-64 server, 2 x 20 cores, SMT on, bare metal, 2.3 GHz fixed, turbo off, default idle states).
Envoy v1.40.2, our own build with the deferred-span patch, in every arm; 4 workers on CPUs 0-3 with their SMT
siblings idle, `exact_balance` on (the price list's base config); Nighthawk as the client (16 x 32
connections, open loop, `--prefetch-connections`, `--max-pending-requests 100`,
`--experimental-h1-connection-reuse-strategy lru`); the origin (`nginx:alpine`) and
an OpenTelemetry collector (pinned image) in Docker; everything over loopback. One shape: HTTP/1.1, 4 KB proxied
responses at 5,200 requests per second.

| Arm | What it is |
|---|---|
| `off` | the deferred-span change off (runtime key `envoy.reloadable_features.otel_tracer_deferred_span` false) |
| `on` | the change on |
| `off-A2` | identical to `off` (the A/A arm) |

Tracing is on at 0% sampling in every arm.

Every leg is a fresh Envoy process (25 s of load, the last 20 s measured). 48 rounds ran every arm once, in
Williams order from a seed fixed before the run: 144 scored legs and one floor leg. The comparison, the round
count and the analysis were fixed before the first leg. The metric is the proxy's CPU cycles per response
(user and kernel, `cycles_total`), compared as d = 100 ln(c_on / c_off) per round.

## The row

| Row | Compared with | Result | n |
|---|---|---|---|
| `on` | `off` | -1.86% (95% interval [-2.14, -1.58]; widened [-2.57, -1.15]) | 48 rounds |
| `off-A2` (A/A) | `off` | +0.12% (widened [-0.58, +0.83]) | 48 rounds |

No round was dropped. The point and the 95% interval are the run's own analysis
(`otel-restart/sb/rs-otel/results.json`, `analysis.shapes.s.vs_base.on.cycles_total.paired`, and `summary.md`). The
widened interval is the one the price list quotes: the mean of the per-round log ratios (`log_mean_pct`
-1.880, `log_pcts` in the same record) with a half-width of 1.96 x sqrt(SE^2 + 0.34^2) for the spread between
sessions, converted to percent.

The price list's published figure for this change is −2.88%, measured as a different comparison (the patched build against the official binary). The two figures are not reconciled; the gap is open.

## The archive

| Path | Contents |
|---|---|
| `otel-restart/sb/rs-otel/` | The run: `experiment.json` (the config as run, with the binary pins and validity limits), `legs.jsonl` (one record per leg), `results.json` and `summary.md` (the run's analysis), `status.json`, `log.txt`, the Envoy bootstrap of each arm (`envoy-bootstrap-<arm>.json`), the collector's config, per leg `nighthawk/`, `perf/`, `logs/` and `ss/`, per arm `stats/` and `config_dump/` (gzip), and per run `origin/` |
| `otel-restart/sb/smoke/smoke-rs-otel/` | The one-round smoke of the run before the session; nothing in it is scored |
| `otel-restart/sb/state/sets-rs-otel.txt` | The validity setting released with the run (the client busy limit) |

## Binaries

Our own build of Envoy v1.40.2 with the deferred-span patch (pinned by sha256 in `experiment.json`), in every
arm. Nighthawk pinned by sha256 in `experiment.json`. No binary is in the archive.

`metadata.harness` in `results.json` reads `0.1.0 (uncommitted)`: the bench box got the harness as an archive
without a commit file.

## Left out

The session ran other blocks besides this run. Only this run, its smoke and its validity setting are published;
everything else of the session is left out, including the session's shared logs and box-state records (chain,
queue, event and ledger logs, the gate files, the go file, the clean proofs, the foreign-activity checks and
`state/`), because they cover the other blocks as well. The gates `.env` files are never published.

## What was changed

6 of the 1,086 files of the archive (this file not counted) differ from the files the run wrote. No measured
value was changed.

- **The CPU model** is written `x86-64 server CPU (2016)` (12 places in 6 files: `cpu_model` and
  `machine_label` in the run configs and results).
- Home directory prefixes, the user name and local network addresses: none occur in these files.

Hashes recorded in the run (`config_sha256`, `bootstrap_sha256`) were computed on the text as run and may not
match a changed file.
