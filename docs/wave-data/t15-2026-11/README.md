# Worker balance and rate ladder data (T15): the raw records

The raw records of the pre-registered session that measured how unevenly Envoy's workers share lopsided
traffic, what three settings do about it, and whether two earlier price-list effects change with load. Assets
of the release of tag `t15-2026-11` of https://github.com/We-Amp/envoy-price-list: three archives, one per
window of the session and one for the rows (`t15-2026-11-data-worker-balance-rates-d1.tar.gz`, `-d2.tar.gz`,
`-rows.tar.gz`). `SHA256SUMS` beside the archives holds their sha256. This file is in each archive's directory.

## What the session measured

One session in two windows on the bench box of the earlier waves (`bench-x86_64`: a 2016 two-socket x86-64
server, 2 x 20 cores, SMT on, bare metal, 2.3 GHz fixed, turbo off, default idle states). Envoy v1.40.2 with 4
workers on CPUs 0-3 and their SMT siblings idle; Nighthawk as the client; the origin (`nginx:alpine`, pinned
digest, in Docker); everything over loopback. HTTP/1.1, 4 KB proxied responses.

Every leg is a fresh Envoy process (25 s of load, the last 20 s measured), so the arms of a run are compared
across restarts. Rounds run every arm once (in every shape or rate of the run), in Williams order from a seed
fixed before the session. Each run carries an identical-configuration arm against its reference (the A/A row of
that run). The comparisons, the round counts and the analysis were fixed before the first leg; during the
windows the chains printed only validity, drop counts and pass or fail of the checks, and the per-leg metrics
stayed sealed in `sealed-metrics.jsonl.gz` and `sealed-stats.tar.gz`. The rows were computed once, after the
second window.

Two metrics:

- **CPU per request**, in log points: d = 100 ln(c_arm / c_ref), where c is the Envoy process's CPU cycles
  (user and kernel) divided by the responses in the measured window. In percent: 100 (e^(d/100) - 1).
- **The busiest worker's share of worker CPU time**, S: the largest of the four workers' shares of on-CPU time
  over the measured window (0.25 is even). Rows give the change in S in share points (100 x the change).

| Run | Window | Arms | Load | Rounds | Legs |
|---|---|---|---|---|---|
| `t15-t5o-hi7808` | `d1` | `dfs-off`, `dfs-on`, `dfs-off-A2` | 2,560, 5,200 and 7,808 req/s at 512 connections | 18 | 165 |
| `t15-t5h-hi7808` | `d1` | `off`, `h20`, `off-A2` | the same three rates | 18 | 165 |
| `t15-t1c-x1-W4` | `d2` | `kernel`, `exact`, `shared`, `recycle`, `exact-A2` | shape W4 at 3,120 req/s | 30 | 151 |
| `t15-t1c-x2-K4` | `d2` | the same five | shape K4 at 3,120 req/s | 30 | 151 |
| `t15-t1c-churn` | `d2` | the same five | 5,200 req/s, a new connection every 10 requests | 30 | 151 |

Legs include the floor legs of each run. The arms:

- **Rate ladder.** `dfs-on` against `dfs-off`: a deferred tracing span at 0% sampling, on our own build of
  v1.40.2 with that patch. `h20` against `off`: 20 constant response headers, on the official v1.40.2 release
  binary. Both runs use the price list's base config (`exact_balance` on). Each effect is measured at three
  rates; the interaction rows compare the effect at 7,808 req/s with the effect at 2,560 req/s.
- **Worker balance.** All on the official v1.40.2 release binary. `kernel` is Envoy's default (no connection
  balancer, `reuse_port` on). `exact` is `exact_balance`, `shared` a single shared listen socket, `recycle` a
  limit of 1,000 requests per downstream connection. Shape W4: 16 client connections, one per client worker; 4 of
  them carry 76.9% of the requests. Shape K4: 32 connections, two per client worker; 8 of them carry 98.8% of the
  requests. `churn`: even traffic, the client reconnecting every 10 requests (520 new connections per second).
  Open-loop schedule, one request in flight per connection.

## The rows

The rows as computed once (`worker-balance-rates-rows/t15-rows.txt` and `.json`). CPU rows are in percent,
converted from the rows' log points; the interval is the one the rows quote (for CPU rows the wider of the 95%
interval and the interval widened by the between-session spread; for share rows the 95% interval). The label is
the price list page's rule for CPU rows, and a 5-point line for share rows; all rows are from one session.

### Worker balance

| Row | Setting | Compared with | Result [interval] | Label |
|---|---|---|---|---|
| T1C-S-W4-recycle | `recycle`, shape W4 | `kernel` | busiest share -13.78 points [-16.60, -10.96] | at or over the 5-point line; one session |
| T1C-S-W4-exact | `exact`, shape W4 | `kernel` | -2.81 points [-5.90, +0.28] | under the 5-point line: no claim |
| T1C-S-W4-shared | `shared`, shape W4 | `kernel` | +1.73 points [-3.27, +6.73] | under the 5-point line: no claim |
| T1C-d-W4-recycle | `recycle`, shape W4 | `kernel` | CPU -0.23% [-1.99, +1.55] | under about 1% from one session: not a finding by the page's rule |
| T1C-d-W4-exact | `exact`, shape W4 | `kernel` | CPU +0.66% [-1.56, +2.92] | under about 1% from one session: not a finding by the page's rule |
| T1C-d-W4-shared | `shared`, shape W4 | `kernel` | CPU -0.83% [-3.68, +2.10] | under about 1% from one session: not a finding by the page's rule |
| T1C-S-K4-exact | `exact`, shape K4 | `kernel` | busiest share -16.31 points [-19.32, -13.30] | at or over the 5-point line; one session |
| T1C-S-K4-recycle | `recycle`, shape K4 | `kernel` | -10.89 points [-13.76, -8.02] | at or over the 5-point line; one session |
| T1C-S-K4-shared | `shared`, shape K4 | `kernel` | -2.56 points [-6.97, +1.85] | under the 5-point line: no claim |
| T1C-d-K4-exact | `exact`, shape K4 | `kernel` | CPU +3.15% [+1.43, +4.91] | 2% and over: one session |
| T1C-d-K4-recycle | `recycle`, shape K4 | `kernel` | CPU -0.55% [-2.07, +0.98] | under about 1% from one session: not a finding by the page's rule |
| T1C-d-K4-shared | `shared`, shape K4 | `kernel` | CPU +0.30% [-1.66, +2.30] | under about 1% from one session: not a finding by the page's rule |
| T1C-d-churn-exact | `exact`, `churn` | `kernel` | CPU +1.19% [+0.43, +1.95] | between 1% and 2%, widened interval excludes zero |
| T1C-d-churn-shared | `shared`, `churn` | `kernel` | CPU -0.85% [-1.60, -0.10] | under about 1% from one session: not a finding by the page's rule |
| T1C-d-churn-recycle | `recycle`, `churn` | `kernel` | CPU +0.03% [-0.70, +0.77] | configured, never reached at this shape |

The 15 worker-balance rows are one Holm family (m = 15). Loopback has no RSS, no NIC queues and no interrupt
steering, so these rows hold for loopback on this CPU. The CPU rows include the effect of the more even spread.

### Rate ladder

| Row | Setting | Compared with | Result [interval] | Label |
|---|---|---|---|---|
| T5-E-O-lo | `dfs-on` at 2,560 req/s | `dfs-off` | CPU -1.53% [-2.33, -0.72] | between 1% and 2%, widened interval excludes zero |
| T5-E-O-mid | `dfs-on` at 5,200 req/s | `dfs-off` | CPU -2.05% [-2.76, -1.34] | 2% and over: one session |
| T5-E-O-hi | `dfs-on` at 7,808 req/s | `dfs-off` | CPU -2.40% [-3.17, -1.63] | 2% and over: one session |
| T5-I-O | the `dfs-on` effect at 7,808 against 2,560 req/s | | -0.89% [-1.81, +0.04] | under about 1% from one session: not a finding by the page's rule |
| T5-E-H-lo | `h20` at 2,560 req/s | `off` | CPU +3.23% [+2.37, +4.09] | 2% and over: one session |
| T5-E-H-mid | `h20` at 5,200 req/s | `off` | CPU +4.16% [+3.16, +5.17] | 2% and over: one session |
| T5-E-H-hi | `h20` at 7,808 req/s | `off` | CPU +4.41% [+3.59, +5.25] | 2% and over: one session |
| T5-I-H | the `h20` effect at 7,808 against 2,560 req/s | | +1.15% [+0.12, +2.19] | between 1% and 2%, widened interval excludes zero |

The 8 rate-ladder rows are one Holm family (m = 8). The published price-list figure for the OpenTelemetry deferred-span change and these figures are not reconciled; the gap is open, and the write-up follows.

The settings and shapes of this session were chosen by a short restart screen and by feasibility checks, used
only to choose what to measure; their records are not in this release (see "Left out").

## The archives

In the table, `d*` stands for `worker-balance-rates-d1` (window `d1`) and `worker-balance-rates-d2` (window `d2`).

| Path | Contents |
|---|---|
| `d*/t15/` | The runs directory of each window as copied from the bench box at the end of the window |
| `d*/t15/run-t15-runs/<run>/` | The five scored runs |
| `d*/t15/smoke-t15-pre/`, `smoke-t15-runs/`, `a9-t15-pre/`, `a9/` | The one-round smokes of each run (before the session and at the start of its chain) and the short check runs before the session, with their reports; nothing in them is scored |
| `d*/t15/frozen-t15-pre/`, `frozen-t15-runs/`, `freeze-*.txt`, `frozen-check-*.txt` | The validity references frozen from each run's own smoke, the hashes of what was frozen, and the check of the frozen inputs at the start of each chain |
| `d*/t15/validate/`, `validate.txt` | The configs' validation before the first leg |
| `d*/t15/inst/k-perf/` | The instrument check of the window (the counting window of `perf` against the load window) |
| `d*/t15/session/` | The blind summary of each run, as printed during the window |
| `d*/t15/go-*`, `frozen-go-*` | The release of the runs of each chain; `go-t15-d2.txt` names the two shapes chosen for window `d2` |
| `d*/t15/chain-*`, `queue-*.log`, `events-*.log`, `ledger-*.jsonl` | The session logs |
| `d*/t15/state/`, `cleanproof-*.txt`, `foreign-*.txt` | The box state at the start and end of each chain (processes, containers, listeners, timers, login sessions) |
| `worker-balance-rates-rows/t15-rows.json`, `t15-rows.txt` | The rows as computed once over both windows: per run the kept and dropped rounds, the A/A rows, every effect row with its per-round values, its intervals and Holm-adjusted p, and the readings |
| `worker-balance-rates-rows/t15-rows.computed` | The time the rows were computed |

A run directory has the layout of the first wave release (`docs/wave-data/README.md`): `experiment.json` (the
config as run), `legs.jsonl` (one record per leg), `sealed-metrics.jsonl.gz` (the per-leg metrics the rows are
computed from), `sealed-stats.tar.gz` (the per-leg Envoy stats, sealed with the metrics), `results.json`,
`summary.md`, `status.json`, `log.txt`, the Envoy bootstrap of each arm (`envoy-bootstrap-<arm>.json`), and per
leg `nighthawk/`, `stats/`, `config_dump/` (gzip), `logs/`, `ss/` and `origin/`.

## Binaries

The official `envoy-1.40.2-linux-x86_64` release asset in every arm of the worker-balance runs and of the
headers run; our own build of v1.40.2 with the deferred-span patch in every arm of the tracing run (pinned by
sha256 in `experiment.json`). Nighthawk builds pinned by sha256 in `experiment.json` and checked at the start
and end of every chain. No binary is in the archives.

## Left out

- **The restart screen** that chose the worker-balance shapes (window `d1`): the screen run, its smokes, its short
  check run and every file of its own (its check reports, frozen references, freeze hashes, blind summaries,
  settings records and config validation), 1,378 files, and the screen's record in window `d2` (1 file). The
  screen was a selection step only; the chain logs still name the run and its validity.
- **The feasibility legs and the recycle check legs** of window `d1` (54 files each): one-worker and short
  restart legs on the screen's shapes, run before the session to decide what could be measured. Left out: their
  measured legs; their pass/fail summaries (`a9/feas.*`, `a9/recycle.*`) and validated configs
  (`validate/t15-feas/`, `validate/t15-a9-recycle/`) hold no figures and are kept.
- **The gates files** of each chain (4 files, `gates-*.env`). The gate values are printed in the chain logs.
- **Packed copies**: the copy of each window's directory taken after its first chain (`t15-pre`). Every file in
  it is in the window's later copy, which is the one published; only `state/own-sessions.txt` differs (the later
  copy lists the later logins).
- **The operator's side of the windows**: the transcripts and return codes of the logins that started each
  chain, waited for it, collected its directory and checked the box afterwards, and the windows' completion
  markers. They hold no record the rows read.
- **In the rows files**, the descriptive figures printed beside the rows (per-arm means and their intervals, 5
  entries) and the screen figures (1 entry) are left out of `t15-rows.json`; the rows, their intervals, readings
  and per-round values are complete.

## What was changed

123 of the 5,246 files of the archives (this file not counted) differ from the files the session wrote. No
measured value was changed: every change is inside a text string or a tar header, or leaves an entry out; in
every changed text file except the two listings and the two rows files below, the numbers outside the replaced
strings are the same before and after.

- **Home directory prefixes** are written `~` (4,304 places in 28 files).
- **The user name** outside a path is written `user` (22 places in 6 files: login session lists and process
  records).
- **Local network addresses** are written `<box address>` (the bench box) and `<operator address>` (the machine
  the windows were started from) (8 places in 8 files, in `state/`).
- **The CPU model** is written `x86-64 server CPU (2016)` (103 places in 63 files: `cpu_model` and
  `machine_label` in the run configs and results).
- **The owner name in the tar headers** of each `sealed-stats.tar.gz` is written `user` (20 archives); the
  members (names, bytes, order, modes and times) are unchanged, and the gzip header carries no time or name.
- **The directory listings of the bench box** in `state/start-state.json` (`home` and `epl`, one file per window)
  keep only the entries of this session; the other entries, those of other studies on the same box, are counted
  and not named: "(and N entries of other studies, not listed)".
- **The rows files** leave out the beside and screen figures (above) and give the path of the lock file inside
  the archives.

Hashes recorded in the runs (`config_sha256`, `bootstrap_sha256`, the freeze files, the seals) were computed on
the files as written and may not match a changed file.
