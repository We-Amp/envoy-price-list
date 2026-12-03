# Worker count under a container CPU limit (T7, T7-F15b): the raw records

The raw records of two sessions that measured what Envoy's worker count costs in CPU per request when Envoy runs
under a container CPU limit: **T7**, one pre-registered session under a 2-CPU limit at four request rates, and
**T7-F15b**, a separate session under a 1.5-CPU limit with its own plan and its rows computed once. Assets of the release of tag `t7-2026-12` of
https://github.com/We-Amp/envoy-price-list: three archives, one per session and one for the rows of both
(`t7-2026-12-data-worker-count-limit-2cpu.tar.gz`, `-1p5cpu.tar.gz`, `-rows.tar.gz`). `SHA256SUMS` beside the
archives holds their sha256. This file is in each archive's directory.

The two sessions are separate experiments, each with its own plan, freeze, window and rows computed once. Their
rows stay separate, and this release sets no figure of one session against the other.

## What the sessions measured

Both sessions ran on the bench box of the earlier waves (`bench-x86_64`: a 2016 two-socket x86-64 server, 2 x 20
cores, SMT on, bare metal, CPU frequency scaling left at the server's settings, turbo off, default idle states).
The official Envoy v1.40.2 release binary, run in its own Docker container on the libraries of the official
container image (`envoyproxy/envoy@sha256:8de97e654644827d62afdbf7e1d3dc9fee01a8690d410dd1c63a30dc6b6cecbb`), one
container per leg on the host network, cgroup v2. The container sees 8 CPUs (`--cpuset-cpus 0-7`, their SMT
siblings left idle); the limit is set with `--cpus`, which writes `cpu.max` with the kernel's 100 ms period; the
no-limit arms have `max`. Nighthawk as the client (16 client workers x 32 connections, 512, open loop); the
origin (`nginx:alpine`, pinned digest, in Docker); client, origin and harness on other CPUs of the same machine;
everything over loopback. HTTP/1.1, 4 KB proxied responses, `exact_balance` on every arm (Envoy's own default is
no balancer).

Every leg is a fresh container and Envoy process (25 s of load, the last 20 s measured), so the arms are compared
across restarts. Each round runs every arm at every rate of the run once, in Williams order from a seed fixed before
the session; 30 rounds. Each run carries an identical-configuration arm against its reference (the A/A rows). The
comparisons, the round counts, the families and the analysis were fixed before the first leg; during the window
the chain printed only each leg's validity, the reason words for an invalid leg, invalid counts and achieved
rates; the per-leg metrics and the carried-or-short counts stayed sealed in `sealed-metrics.jsonl.gz`,
`sealed-stats.tar.gz` and `sealed-session.json`. The rows of each session were computed once, after its final
clean proof.

Two leading measures, each per request, in log points (lp): d = 100 ln(x_arm / x_ref); in percent
100 (e^(d/100) - 1):

- **CPU time per request** (family F-t, leads): the container's CPU time from `cpu.stat` (`usage_usec`) over the
  measured window, divided by the responses in that window.
- **Cycles per request** (family F-c): the Envoy process's CPU cycles (user and kernel) from `perf`, divided by
  the responses.

Beside them: the periods that ran out of quota (`nr_throttled`, family F-θ, counts), the capacity counts (in how
many of the 30 starts an arm carried its rate), and the CPUs used (u) as a measured table.

| Session | Run | Arms | Rates (req/s) | Rounds | Legs |
|---|---|---|---|---|---|
| T7 (window M, 2 December 2026) | `t7-c` | `W2` (Envoy's own choice of 2 under the limit), `W2-A2` (its copy), `W4`, `W8`, all under a 2-CPU limit; `W2nl`, `W8nl` with no limit | 2,080 (`lo`), 5,824 (`hi`), 6,656 (`near`), 7,072 (`top`) | 30 | 721 |
| T7-F15b (window F15b-S, 3 December 2026) | `t7-f15` | `F1` (Envoy's own choice of 1 under the limit), `F1-A2` (its copy), `F2`, all under a 1.5-CPU limit | 2,080 (`lo`, the rows), 6,656 (`ceil`, capacity and the measured table only) | 30 | 181 |

Legs include one floor leg per run. "Envoy's own choice" is the worker count v1.40.2 started without
`--concurrency` under that limit, checked before each session from `/server_info` and the worker thread count;
the reference arm runs at that count.

## The rows: T7, 2-CPU limit

The rows as computed once (`worker-count-limit-rows/t7/t7-rows.txt` and `.json`). The interval is the one the rows
quote (the wider of the 95% t interval and the interval widened by the between-session spread,
1.96 x sqrt(SE^2 + 0.34^2)); Holm p within the family (F-t m = 21, F-c m = 23, F-θ m = 8). All rows are from one
session.

### F-t: CPU time per request

| Row | Comparison | Rate (req/s) | Point (lp) | Quoted (lp) | In percent | Holm p | Reading |
|---|---|---|---|---|---|---|---|
| T7C-dt-W4-lo | `W4` against `W2` | 2,080 | +6.34 | [+5.58, +7.11] | +6.5% [+5.7%, +7.4%] | < 0.0001 | a finding (Holm) |
| T7C-dt-W4-hi | `W4` against `W2` | 5,824 | +10.12 | [+9.31, +10.92] | +10.6% [+9.8%, +11.5%] | < 0.0001 | a finding (Holm) |
| T7C-dt-W4-near | `W4` against `W2` | 6,656 | +10.27 | [+9.42, +11.13] | +10.8% [+9.9%, +11.8%] | < 0.0001 | a finding (Holm) |
| T7C-dt-W4-top | `W4` against `W2` | 7,072 | +10.10 | [+9.17, +11.03] | +10.6% [+9.6%, +11.7%] | < 0.0001 | a finding (Holm) |
| T7C-dt-W8-lo | `W8` against `W2` | 2,080 | +8.80 | [+8.08, +9.52] | +9.2% [+8.4%, +10.0%] | < 0.0001 | a finding (Holm) |
| T7C-dt-W8-hi | `W8` against `W2` | 5,824 | +22.63 | [+21.80, +23.45] | +25.4% [+24.4%, +26.4%] | < 0.0001 | a finding (Holm) |
| T7C-dt-W8-near | `W8` against `W2` | 6,656 | +22.87 | [+22.07, +23.67] | +25.7% [+24.7%, +26.7%] | < 0.0001 | a finding (Holm) |
| T7C-dt-W8-top | `W8` against `W2` | 7,072 | +22.74 | [+21.84, +23.63] | +25.5% [+24.4%, +26.7%] | < 0.0001 | a finding (Holm) |
| T7C-L2t-lo | `W2` against `W2nl` (the limit at 2 workers) | 2,080 | +0.22 | [-0.54, +0.98] | +0.2% [-0.5%, +1.0%] | 1 | no difference resolved |
| T7C-L2t-hi | `W2` against `W2nl` | 5,824 | -0.02 | [-0.84, +0.81] | -0.0% [-0.8%, +0.8%] | 1 | no difference resolved |
| T7C-L2t-near | `W2` against `W2nl` | 6,656 | +0.24 | [-0.58, +1.06] | +0.2% [-0.6%, +1.1%] | 1 | no difference resolved |
| T7C-L2t-top | `W2` against `W2nl` | 7,072 | +1.42 | [+0.27, +2.58] | +1.4% [+0.3%, +2.6%] | 0.0551 | no difference resolved |
| T7C-L8t-lo | `W8` against `W8nl` (the limit at 8 workers) | 2,080 | -0.07 | [-0.77, +0.62] | -0.1% [-0.8%, +0.6%] | 1 | no difference resolved |
| T7C-L8t-hi | `W8` against `W8nl` | 5,824 | +0.07 | [-0.72, +0.85] | +0.1% [-0.7%, +0.9%] | 1 | no difference resolved |
| T7C-L8t-near | `W8` against `W8nl` | 6,656 | +0.44 | [-0.36, +1.24] | +0.4% [-0.4%, +1.2%] | 0.4293 | no difference resolved |
| T7C-L8t-top | `W8` against `W8nl` | 7,072 | -0.42 | [-1.18, +0.35] | -0.4% [-1.2%, +0.3%] | 0.3072 | no difference resolved |
| T7C-St-lo | `W8nl` against `W2nl` (no limit on either) | 2,080 | +9.10 | [+8.38, +9.81] | +9.5% [+8.7%, +10.3%] | < 0.0001 | a finding (Holm) |
| T7C-St-hi | `W8nl` against `W2nl` | 5,824 | +22.54 | [+21.69, +23.40] | +25.3% [+24.2%, +26.4%] | < 0.0001 | a finding (Holm) |
| T7C-St-near | `W8nl` against `W2nl` | 6,656 | +22.67 | [+21.82, +23.52] | +25.4% [+24.4%, +26.5%] | < 0.0001 | a finding (Holm) |
| T7C-St-top | `W8nl` against `W2nl` | 7,072 | +24.58 | [+23.59, +25.57] | +27.9% [+26.6%, +29.1%] | < 0.0001 | a finding (Holm) |
| T7F-dt-lo | `F2` against `F1` under 1.5 CPUs (T7's side run) | 2,080 | | | | | Not resolved: did not run (below) |

### F-c: cycles per request

| Row | Comparison | Rate (req/s) | Point (lp) | Quoted (lp) | In percent | Holm p | Reading |
|---|---|---|---|---|---|---|---|
| T7C-d-W4-lo | `W4` against `W2` | 2,080 | +8.90 | [+8.06, +9.74] | +9.3% [+8.4%, +10.2%] | < 0.0001 | a finding (Holm) |
| T7C-d-W4-hi | `W4` against `W2` | 5,824 | +8.65 | [+7.84, +9.46] | +9.0% [+8.2%, +9.9%] | < 0.0001 | a finding (Holm) |
| T7C-d-W4-near | `W4` against `W2` | 6,656 | +8.74 | [+7.91, +9.58] | +9.1% [+8.2%, +10.1%] | < 0.0001 | a finding (Holm) |
| T7C-d-W4-top | `W4` against `W2` | 7,072 | +8.54 | [+7.63, +9.44] | +8.9% [+7.9%, +9.9%] | < 0.0001 | a finding (Holm) |
| T7C-d-W8-lo | `W8` against `W2` | 2,080 | +12.10 | [+11.30, +12.90] | +12.9% [+12.0%, +13.8%] | < 0.0001 | a finding (Holm) |
| T7C-d-W8-hi | `W8` against `W2` | 5,824 | +20.69 | [+19.88, +21.51] | +23.0% [+22.0%, +24.0%] | < 0.0001 | a finding (Holm) |
| T7C-d-W8-near | `W8` against `W2` | 6,656 | +20.54 | [+19.76, +21.32] | +22.8% [+21.8%, +23.8%] | < 0.0001 | a finding (Holm) |
| T7C-d-W8-top | `W8` against `W2` | 7,072 | +20.31 | [+19.45, +21.17] | +22.5% [+21.5%, +23.6%] | < 0.0001 | a finding (Holm) |
| T7C-L2-lo | `W2` against `W2nl` | 2,080 | +0.41 | [-0.47, +1.30] | +0.4% [-0.5%, +1.3%] | 1 | no difference resolved |
| T7C-L2-hi | `W2` against `W2nl` | 5,824 | -0.07 | [-0.91, +0.76] | -0.1% [-0.9%, +0.8%] | 1 | no difference resolved |
| T7C-L2-near | `W2` against `W2nl` | 6,656 | +0.28 | [-0.51, +1.06] | +0.3% [-0.5%, +1.1%] | 1 | no difference resolved |
| T7C-L2-top | `W2` against `W2nl` | 7,072 | +1.38 | [+0.31, +2.45] | +1.4% [+0.3%, +2.5%] | 0.0294 | a finding (Holm) |
| T7C-L8-lo | `W8` against `W8nl` | 2,080 | -0.03 | [-0.75, +0.69] | -0.0% [-0.7%, +0.7%] | 1 | no difference resolved |
| T7C-L8-hi | `W8` against `W8nl` | 5,824 | +0.08 | [-0.70, +0.86] | +0.1% [-0.7%, +0.9%] | 1 | no difference resolved |
| T7C-L8-near | `W8` against `W8nl` | 6,656 | +0.42 | [-0.37, +1.21] | +0.4% [-0.4%, +1.2%] | 0.5005 | no difference resolved |
| T7C-L8-top | `W8` against `W8nl` | 7,072 | -0.37 | [-1.13, +0.38] | -0.4% [-1.1%, +0.4%] | 0.4118 | no difference resolved |
| T7C-S-lo | `W8nl` against `W2nl` | 2,080 | +12.54 | [+11.78, +13.30] | +13.4% [+12.5%, +14.2%] | < 0.0001 | a finding (Holm) |
| T7C-S-hi | `W8nl` against `W2nl` | 5,824 | +20.53 | [+19.68, +21.39] | +22.8% [+21.7%, +23.9%] | < 0.0001 | a finding (Holm) |
| T7C-S-near | `W8nl` against `W2nl` | 6,656 | +20.39 | [+19.57, +21.22] | +22.6% [+21.6%, +23.6%] | < 0.0001 | a finding (Holm) |
| T7C-S-top | `W8nl` against `W2nl` | 7,072 | +22.06 | [+21.11, +23.01] | +24.7% [+23.5%, +25.9%] | < 0.0001 | a finding (Holm) |
| T7C-I-W4 | the `W4` effect at 6,656 against 2,080 req/s, per round | | -0.15 | [-1.13, +0.83] | | 1 | differed by less than 1 point |
| T7C-I-W8 | the `W8` effect at 6,656 against 2,080 req/s, per round | | +8.44 | [+7.52, +9.35] | | < 0.0001 | the extra cost of 8 workers changed between 2,080 and 6,656 req/s |
| T7F-d-lo | `F2` against `F1` under 1.5 CPUs (T7's side run) | 2,080 | | | | | Not resolved: did not run (below) |

The `T7C-L2` pair at 7,072 req/s: in cycles per request a finding at +1.38 lp, between 1% and 2% and a finding only
because the widened interval excludes zero; in CPU time per request (the leading measure) no difference resolved
(Holm p 0.0551). Every `W2` period at that rate stayed within quota.

### F-θ, capacity and A/A

- **F-θ** (8 rows, `T7C-θ-W4-*`, `T7C-θ-W8-*`): no period ran out of quota in any start of either arm (0 in 30
  starts) on every limited arm at every rate; p 1, Holm p 1. This is a steady load: it cannot show throttling below
  the limit; bursty traffic can, and these sessions did not measure it.
- **Capacity:** every main-run cell (`W2`, `W2-A2`, `W4`, `W8`, `W2nl`, `W8nl` at each of the four rates) carried
  its rate in 30 of 30 starts.
- **A/A:** all 12 main-run A/A rows (`T7C-A1-*`, `T7C-A1t-*`, `T7C-A1θ-*`, `W2-A2` against `W2`) PASS.
- **Measured table** (`measured` in the JSON): the CPUs used (u) and the share of the limit (u_L) per arm and rate,
  mean with 95% t interval; outside every family, no test.

**T7's side run.** The plan included a 1.5-CPU side run (`F1`, `F1-A2`, `F2`) in the same session. It was held
before window M after the feasibility checks and did not run; its two rows (`T7F-dt-lo`, `T7F-d-lo`) are Not
resolved and keep their places in the family sizes (m = 21 and 23). The rows file's own strings for it ("fewer than
27 complete rounds", "the chain ended first", `T7F-A1 FAIL`, `T7F-A1t FAIL`, its capacity lines "0 of 0") are what
the rows code prints for a run with no data: no A/A check failed and no leg of it ran. Its validated configs
(`validate/t7-f15*`, `validate/smoke-t7-f15`) are in the 2-CPU archive; they hold no figure. The 1.5-CPU limit was
then measured in the separate session T7-F15b below.

## The rows: T7-F15b, 1.5-CPU limit

The rows as computed once (`worker-count-limit-rows/t7-f15b/t7-rows.txt` and `.json`). T7-F15b is its own session;
each of its two rows is tested at a multiplier set before the session (x21 for CPU time, x23 for cycles); the two
rows form no family of their own and sit outside T7's families. One session, at 2,080 req/s.

| Row | Measure | Comparison | Point (lp) | Quoted (lp) | In percent | Adjusted p | Reading |
|---|---|---|---|---|---|---|---|
| F15b:T7F-dt-lo | CPU time per request (leads) | `F2` (2 workers) against `F1` (Envoy's own choice of 1) | +9.56 | [+8.80, +10.32] | +10.0% [+9.2%, +10.9%] | < 0.0001 (x21) | a finding |
| F15b:T7F-d-lo | cycles per request | `F2` against `F1` | +15.52 | [+14.59, +16.44] | +16.8% [+15.7%, +17.9%] | < 0.0001 (x23) | a finding |

- **A/A:** `F15b:T7F-A1` (cycles) and `F15b:T7F-A1t` (CPU time), `F1-A2` against `F1` at 2,080 req/s: both PASS.
- **Capacity:** every cell (`F1`, `F1-A2`, `F2` at 2,080 and 6,656 req/s) carried its rate in 30 of 30 starts.
- **Periods out of quota:** 0 on all 180 scored legs.
- **Measured table** (`measured` in the JSON): u and u_L per cell. At 6,656 req/s there is no per-request row; the
  table is the only figure there.

## The archives

In the table, `<s>` stands for `worker-count-limit-2cpu` (T7, window M) and `worker-count-limit-1p5cpu` (T7-F15b,
window F15b-S).

| Path | Contents |
|---|---|
| `<s>/t7/` | The runs directory of the window as copied from the bench box at the end of the window |
| `<s>/t7/run-t7-runs/<run>/` | The scored run (`t7-c` or `t7-f15`) |
| `<s>/t7/smoke-t7-pre/`, `smoke-t7-runs/`, `a9-t7-pre/`, `a9/` | The one-round smokes of the run (before the session and at the start of its chain) and the short check run before the session, with their reports; nothing in them is scored |
| `<s>/t7/frozen-t7-pre/`, `frozen-t7-runs/`, `freeze-*.txt`, `frozen-check-*.txt`, `frozen-go-*` | The validity references frozen from the run's own smoke, the hashes of what was frozen, and the check of the frozen inputs at the start of each chain |
| `<s>/t7/validate/`, `validate.txt` | The configs' validation before the first leg |
| `<s>/t7/inst/k-perf/`, `inst-k-perf.txt`, `state/k-*.json`, `k-equal.txt` | The instrument check of the window (the counting window of `perf` against the load window) and the platform record (kernel, cgroup controllers, governor, image) compared with the feasibility window's |
| `<s>/t7/feas-F.json`, `go-*`, `go-approved-*` | The pass/fail verdicts of the feasibility window that released the session (no measured figure), and the release of the runs of each chain |
| `<s>/t7/session/` | The blind summary of the run, as printed during the window |
| `<s>/t7/chain-*`, `queue-*.log`, `events-*.log`, `ledger-*.jsonl` | The session logs |
| `<s>/t7/state/`, `cleanproof-*.txt`, `t7proof-*.txt`, `foreign-*.txt`, `t0`, `window` | The box state at the start and end of each chain (processes, containers and their cgroups, listeners, timers, login sessions) and the clean proofs |
| `worker-count-limit-rows/t7/` | T7's rows as computed once: `t7-rows.json`, `t7-rows.txt` (per row the kept and dropped rounds, the per-round values, the intervals, Holm-adjusted p and the reading; the A/A rows, capacity counts, measured table and outcome lines) and `t7-rows.computed` (the time they were computed) |
| `worker-count-limit-rows/t7-f15b/` | T7-F15b's rows, the same files (`t7-f15b-rows.computed` for the time) |

A run directory has the layout of the first wave release (`docs/wave-data/README.md`): `experiment.json` (the
config as run), `envoy-bootstrap.json`, `legs.jsonl` (one record per leg), `sealed-metrics.jsonl.gz` (the per-leg
metrics the rows are computed from, including the `cpu.stat` reads), `sealed-stats.tar.gz` (the per-leg Envoy
stats), `sealed-session.json` (the per-leg tallies, sealed with the metrics), `containers.jsonl` (the container of every leg),
`results.json`, `summary.md`, `status.json`, `log.txt`, and per leg `nighthawk/`, `config_dump/` (gzip), `logs/`,
`ss/` and `origin/`.

## Binaries

The official `envoy-1.40.2-linux-x86_64` release asset in every arm of both sessions, pinned by sha256 in
`experiment.json`, run in the official image named above. Nighthawk builds pinned by sha256 in `experiment.json`. No binary is in the archives.

## Left out

- **The feasibility windows** before each session (for T7 more than one: a defect in one of the harness's own
  checks was fixed between them; one for T7-F15b) and the trial and shakeout runs before them: they decided whether and what could be measured, and
  their figures are not used anywhere. Kept: the verdicts that released each session (`feas-F.json`, pass/fail
  only) and the platform record of T7-F15b's feasibility window (`state/k-F.json`; kernel, cgroup controllers,
  governor and image, no measured figure).
- **The gates files** of each chain (4 files, `gates-*.env`). The gate values are printed in the chain logs.
- **Packed copies**: the copy of each window's directory taken after its first chain (`t7-pre`). Every file in it
  is in the window's later copy, which is the one published; only `state/containers.jsonl` and
  `state/own-sessions.txt` differ (the later copy lists the later containers and logins).
- **The operator's side of the windows**: the transcripts and return codes of the logins that started each chain,
  waited for it, collected its directory and checked the box afterwards, and the windows' completion markers. They
  hold no record the rows read.

## What was changed

75 of the 5,354 files of the archives (this file not counted) differ from the files the sessions wrote. No measured
value was changed: every change is inside a text string or a tar header, or leaves an entry out; in every changed
text file except the two listings and the two rows files below, the numbers outside the replaced strings are the
same before and after.

- **Home directory prefixes** are written `~` (2,204 places in 24 files).
- **The user name** outside a path is written `user` (22 places in 6 files: login session lists and process
  records).
- **Local network addresses** are written `<box address>` (the bench box) and `<operator address>` (the machine
  the windows were started from) (8 places in 8 files, in `state/`).
- **The CPU model** is written `x86-64 server CPU (2016)` (45 places in 29 files: `machine_label` and `cpu_model`
  in the run configs and results).
- **The owner name in the tar headers** of each `sealed-stats.tar.gz` is written `user` (8 archives); the members
  (names, bytes, order, modes and times) are unchanged, and the gzip header carries no time or name.
- **The directory listings of the bench box** in `state/start-state.json` (`home` and `epl`, one file per window)
  keep only the entries of these sessions; the other entries, those of other studies on the same box, appear
  only as a count: "(and N entries of other studies, not listed)".
- **The rows files** give the path of the lock file inside the archives.

Hashes recorded in the runs (`config_sha256`, `bootstrap_sha256`, the freeze files, the seals) were computed on
the files as written and may not match a changed file.
