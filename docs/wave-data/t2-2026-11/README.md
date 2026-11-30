# Config settings data (T2): the raw records

The raw records of the pre-registered session that priced ten Envoy configuration settings, assets of the
release of tag `t2-2026-11` of https://github.com/We-Amp/envoy-price-list: three archives, one per window of
the session and one for the rows (`t2-2026-11-data-config-settings-c1.tar.gz`, `-c2.tar.gz`, `-rows.tar.gz`;
split so that no manifest in git grows past 1 MB). `python3 tools/fetch-wave-data.py --tag t2-2026-11` in that
repository downloads them, checks each archive and every file against the manifests in git, and unpacks them
into `data/waves/<archive's study>/`; `SHA256SUMS` beside the archives holds their sha256. This file is in each
archive's directory.

## What the session measured

One session in two windows on the bench box of the earlier waves (`bench-x86_64`: a 2016 two-socket x86-64
server, 2 x 20 cores, SMT on, bare metal, 2.3 GHz fixed, turbo off, default idle states). The official Envoy
v1.40.2 release binary, 4 workers on CPUs 0-3 with their SMT siblings idle; Nighthawk as the client on 20-31,60-71,
open loop at 5,200 requests per second; the origin (`nginx:alpine`, pinned digest, in Docker) on 32-39,72-79;
everything over loopback. One shape: HTTP/1.1, 4 KB proxied responses.

Every leg is a fresh Envoy process (25 s of load, the last 20 s measured), so the arms of a run are compared
across restarts. Rounds run every arm once, in Williams order from a seed fixed before the session. Each run
carries an identical-configuration arm, `off-A2` against `off` (the A/A row of that run). The metric is the
proxy's CPU cycles per response (`cycles_total`). The comparisons, the round counts and the analysis were fixed
before the first leg; during the windows the chains printed only validity, drop counts and pass or fail of the
checks that each setting acts in its arm's legs (and not in the others), and the per-leg metrics stayed sealed
in `sealed-metrics.jsonl.gz`. The rows were computed once, after the second window.

| Run | Window | Arms | Rounds | Legs | Rows |
|---|---|---|---|---|---|
| `t2c-run1` | `c1` | `off`, `X10-base`, `X10`, `X08`, `R01`, `off-A2` | 36 | 216 | X10 (against `X10-base`), X08, R01 |
| `t2c-run2` | `c1` | `off`, `X09`, `X07`, `X06`, `R04`, `off-A2` | 48 | 288 | X09, X07, X06, R04 |
| `t2c-run3` | `c1` | `off`, `X12`, `off-A2` | 48 | 144 | X12 |
| `t2c-run4` | `c2` | `off`, `X11-base`, `X11`, `off-A2` | 36 | 144 | X11 (against `X11-base`) |
| `t2c-run5` | `c2` | `off`, `X13`, `off-A2` | 48 | 144 | X13 |

Every row other than X10 and X11 is the arm against `off`. The ten rows are one Holm family (m = 10).

| Row | Setting | Compared with | CPU per request [95% interval, widened] |
|---|---|---|---|
| X10 | the same ten HTTP filters that take no action, `disabled: true` per route | the same ten filters enabled (`X10-base`) | −8.67% [−9.33, −8.01] |
| X08 | 20 constant response headers | no added headers | +4.15% [+3.39, +4.91] |
| X11 | a compressor that compresses nothing (content type not in its list), `disabled: true` per route | the compressor enabled (`X11-base`) | −3.12% [−3.85, −2.39] |
| R01 | router `dynamic_stats: false` | the default | −2.92% [−3.65, −2.19] |
| X09 | 5 formatted request headers | no added headers | +2.50% [+1.76, +3.25] |
| X07 | 10 constant response headers | no added headers | +2.33% [+1.58, +3.08] |
| X06 | 5 constant response headers | no added headers | +1.36% [+0.61, +2.11] |
| X12 | route `timeout: 0s` | the default timeout (15 s) | −1.24% [−1.96, −0.52] |
| X13 | route `stat_prefix` | no route stats | +0.73% [+0.01, +1.45] |
| R04 | `stats_matcher` inclusion list | no inclusion list | +0.19% [−0.54, +0.94] |

The widened interval is the 95% interval with the between-session spread added, as the price list quotes it;
the price list's rule decides which case each row is. The ten settings were chosen by quick screens of 19
settings (an in-process loop and a restart screen), used only to choose what to measure; the screens' records
are not in this release.

## The archives

In the table, `c*` stands for `config-settings-c1` (window `c1`) and `config-settings-c2` (window `c2`).

| Path | Contents |
|---|---|
| `c*/t2c/` | The runs directory of each window as copied from the bench box at the end of the window |
| `c*/t2c/run-t2c-runs/t2c-run<k>/` | The five scored runs |
| `c*/t2c/smoke-t2c-pre/`, `smoke-t2c-runs/`, `a9-t2c-pre/`, `a9/` | The one-round smokes of each run (before the session and at the start of its chain) and the short check runs before the session, with their reports; nothing in them is scored |
| `c*/t2c/frozen-t2c-pre/`, `frozen-t2c-runs/`, `freeze-*.txt` | The validity references frozen from each run's own smoke, and the hashes of what was frozen |
| `c*/t2c/validate/`, `validate.txt` | The configs' validation before the first leg |
| `c*/t2c/inst/k-perf/` | The instrument check of the window (the counting window of `perf` against the load window); its eight gate files `perf/w01.csv` to `w08.csv` were collected in a separate copy and are put back at their place |
| `c*/t2c/session/` | The blind summary of each run, as printed during the window |
| `c*/t2c/chain-*`, `queue-*.log`, `events-*.log`, `ledger-*.jsonl` | The session logs |
| `c*/t2c/state/`, `cleanproof-*.txt`, `foreign-*.txt` | The box state at the start and end of each chain (processes, containers, listeners, timers, login sessions) |
| `config-settings-rows/t2c-rows.json`, `t2c-rows.txt` | The rows as computed once over both windows: per run the kept and dropped rounds, the A/A row, every effect row with its per-round values, the 95% and widened intervals and the Holm-adjusted p, and the instruction-count marks of the acts checks |
| `config-settings-rows/t2c-rows.computed` | The time the rows were computed |

A run directory has the layout of the first wave release (`docs/wave-data/README.md`): `experiment.json` (the
config as run), `legs.jsonl` (one record per leg), `sealed-metrics.jsonl.gz` (the per-leg metrics the rows are
computed from), `results.json`, `summary.md`, `status.json`, `log.txt`, the Envoy bootstrap of each arm
(`envoy-bootstrap-<arm>.json`), and per leg `nighthawk/`, `stats/`, `stats-legs/`, `config_dump/` (gzip),
`logs/`, `ss/` and `origin/`.

## Binaries

The official `envoy-1.40.2-linux-x86_64` release asset (sha256 `1d64506e…f03cc`) in every arm. Nighthawk builds
pinned by sha256 in `experiment.json` and checked at the start and end of every chain. No binary is in the
archives.

`metadata.harness` in each run's `results.json` reads `0.1.0 (uncommitted)`: the bench box got the harness as
an archive without a commit file.

## Left out

- **The gates files** of each chain (4 files, `gates-*.env`). The gate values are printed in the chain logs.
- **Packed copies**: the copy of each window's directory taken after its first chain (`t2c-pre`). Every file in
  it is in the window's later copy, which is the one published; only `state/own-sessions.txt` differs (the later
  copy lists the later logins).
- **The first copy of each window's runs directory**, taken before the window's final check of the box and
  replaced by the copy published here (2 files).
- **The operator's side of the windows** (51 files): the transcripts and return codes of the logins that started
  each chain, waited for it, collected its directory and checked the box afterwards, and the windows' completion
  markers. They hold no record the rows read.

## What was changed

95 of the 6,853 files of the archives (this file not counted) differ from the files the session wrote. No measured value was changed:
every change is inside a text string, and in every changed file except the two listings below, the numbers
outside the replaced strings are the same before and after.

- **Home directory prefixes** are written `~` (4274 places in 28 files).
- **The user name** outside a path is written `user` (22 places in 6 files: login session lists and process
  records).
- **Local network addresses** are written `<box address>` (the bench box) and `<operator address>` (the machine
  the windows were started from) (8 places in 8 files, in `state/`).
- **The CPU model** is written `x86-64 server CPU (2016)` (95 places in 55 files: `cpu_model` and
  `machine_label` in the run configs and results).
- **The directory listings of the bench box** in `state/start-state.json` (`home` and `epl`, one file per window)
  keep only the entries of this session; the other entries, those of other studies on the same box, are counted
  and not named: "(and N entries of other studies, not listed)".
- **The rows files** leave out, beside each row, the screen figure that chose it (10 entries in `t2c-rows.txt`,
  20 in `t2c-rows.json`), and give the path of the lock file inside the archives.

Hashes recorded in the runs (`config_sha256`, `bootstrap_sha256`, the freeze files) were computed on the text
as run and may not match a changed file.
