# Arm atomics in Envoy's arm64 builds: where the code generation changed

What is here: the counts and the method. No raw files were kept (the images were removed after each
count), so this table is the record. Every binary in it is an upstream artefact (a dev image is
identified by its tag only), so the counts can be taken again.

## Method

Per aarch64 `envoy` binary: the number of exclusive-pair instructions in its disassembly, counted
per mnemonic with `llvm-objdump -d` (`ldaxr`, `ldxr`, `stlxr`, `stxr`). Release binaries are the
release assets. Builds of `main` are the official dev images of that commit (linux/arm64), pulled by
commit, the binary extracted, the image deleted. The image labels carry no revision, so the tag is
trusted as the build of that commit.

The command, per binary (any `llvm-objdump` that disassembles aarch64; the byte and half-word forms
are folded into their base mnemonic):

```
llvm-objdump -d --no-show-raw-insn BINARY | awk '{print $2}' \
  | grep -E '^(ldadd|ldaddal|ldaddl|ldadda|ldclr|ldset|swp|cas|casal|ldxr|ldaxr|stxr|stlxr)' \
  | sed -E 's/(b|h)$//' | sort | uniq -c
```

Range covered: the merge base of v1.40.0 and `main` (`9e5580933739`, 2026-10-13) to `5e1439980a`
(2026-11-17), 654 commits; commits without a dev image were skipped.

## Counts

| Binary | ldaxr | ldxr | stlxr | stxr | Form |
|---|---|---|---|---|---|
| release v1.39.0, v1.40.0 | 84 | 28 | 86 | 26 | out-of-line helpers (about 110 pairs; v1.40.2 the same order) |
| `main` at `2a39ecbfa9` (parent of step 1) | 84 | 28 | 86 | 26 | out-of-line |
| `main` at `7ffbe9cc49` (2026-10-24), step 1 | 1122 | 1335 | 1147 | 1310 | about 2.5k inline pairs |
| `main` at `28491e9130` (parent of step 2) | as step 1 | | | | |
| `main` at `06e236175a` (2026-10-26), step 2 | 28904 | 15507 | 28773 | 15638 | about 45k inline pairs |
| `main` at `5e1439980a` (2026-11-17) | 29324 | 15693 | 29193 | 15824 | about 45k inline pairs |

## What is measured and what is inferred

- Measured: the counts above, and that neither step is an ancestor of v1.40.2 (`git merge-base
  --is-ancestor`). From that ancestry, not from a count of every release: no 1.40.x release carries
  the inline form, and it is in no release up to v1.40.2.
- Inferred from reading the build files and the compiler source, not confirmed by a compiler
  invocation log: both steps come from compiling aarch64 code against a sysroot without a GCC
  installation, where clang's default for outline atomics is off and it emits inline exclusive pairs
  for the ARMv8.0 baseline. No `-march`, `-mcpu` or `-mno-outline-atomics` flag is involved.
- Inferred, not verified on the archive itself: step 1's pairs are in a prebuilt dependency that was
  rebuilt in that step.
- The controlled pair of builds that isolates the instruction form (one source, two flag sets) is in
  the data archive `arm-lse-llsc`; the end-to-end comparison of the release against a `main` image is
  in the archive `arm-codegen` (`python3 tools/fetch-stats-data.py arm-lse-llsc arm-codegen`).

## Addendum, 2026-12-03

Added after the tag `stats-2026-11`; the table above is unchanged. Every binary below is again an
upstream artefact, pulled by tag for linux/arm64, its `envoy` binary extracted and the image deleted.

### v1.40.2, counted

The table above gives v1.39.0 and v1.40.0 and puts v1.40.2 "the same order". Counted with the
command above, v1.40.2 reads 84, 28, 86 and 26, the same as the two older releases. That count was
taken twice: on the v1.40.2 binary of the end-to-end run (archive `arm-codegen`), and on the binary
in the official image `envoyproxy/envoy:v1.40.2`. The two give the same counts.

### `main` on 2026-12-03

| Binary | ldaxr | ldxr | stlxr | stxr | Form |
|---|---|---|---|---|---|
| release v1.40.2 (image `envoyproxy/envoy:v1.40.2`) | 84 | 28 | 86 | 26 | out-of-line helpers |
| `main` at `c006d6be82` (2026-12-03), image `envoyproxy/envoy:dev-c006d6be82506c61b17a3b3d18cc9fdd1bf06315` | 29559 | 15708 | 29374 | 15893 | inline pairs |

The `main` binary's ELF build ID is the commit id `c006d6be82506c61b17a3b3d18cc9fdd1bf06315`, so this
row, unlike the bisect rows, does not rest on the image tag alone. SHA-256 of the extracted binaries:

- v1.40.2: `b9d6d1e06dd5838a3506de9f4deebad3de9a2ce6cadb87cd76222ca286213baf`
- `main` at `c006d6be82`: `3b9b2c7e1b17597d1bd6e2453277df29c1c5dfa3e263b1bfc5b47a0bca7e2c96`

From 2026-11-17 to 2026-12-03 the `ldaxr` count on `main` went from 29324 to 29559 on the same method.

### Two ways to count

The command above folds the byte and half-word forms (`ldaxrb`, `ldaxrh`, ...) into their base
mnemonic. Counting the exact mnemonics only, for example with
`llvm-objdump -d --no-show-raw-insn BINARY | awk '$2 ~ /^(ldaxr|ldxr|stlxr|stxr)$/'`, gives smaller
numbers for the same binaries:

| Binary | Method | ldaxr | ldxr | stlxr | stxr |
|---|---|---|---|---|---|
| v1.40.2 | folded (this document) | 84 | 28 | 86 | 26 |
| v1.40.2 | exact mnemonic only | 45 | 19 | 47 | 17 |
| `main` at `c006d6be82` | folded (this document) | 29559 | 15708 | 29374 | 15893 |
| `main` at `c006d6be82` | exact mnemonic only | 29309 | 15606 | 29128 | 15787 |

The difference is the byte and half-word forms alone: 39, 9, 39 and 9 on v1.40.2; 250, 102, 246 and
106 on `main`. The two methods give different ratios (for `ldaxr`, `main` over v1.40.2 is about 352
folded and about 651 exact); either way the count rises by more than two orders of magnitude from the
release to `main`. Exclusive loads in total (`ldaxr` plus `ldxr`), exact only: 64 on v1.40.2 and
44915 on `main`. Compare counts only within one method.

### Release state, 2026-12-03

No Envoy release up to v1.40.2 contains the inline form. The second step's commit was later
cherry-picked onto the `release/v1.40` branch (as `2e6a3ce4f7`, merged 2026-11-11), so a v1.40.x
release cut from that branch after that date is expected to carry it. No binary built from that
branch was counted here.
