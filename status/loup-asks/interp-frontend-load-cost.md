# `loup test`: loading a large module graph costs ~11 kB and minutes per source line

Status: much better since Loup 1.36.3 (`main` of 2026-12-31): the module graph loads in about 2 minutes with 3.6 GB,
beside a server build on 4 cores. Not filed.

## What we see (Loup Lite 1.36.1, `loup test`, interpreted `host.dual` modules)

A unit test that only imports the server's module graph and runs nothing peaks at
4,151,272 kB RSS on main c26872f (379,513 source lines under `source/`) and takes about 25 minutes
on a loaded 4-core machine. Bootstrapping a catalog on top adds nothing (4,151,844 kB). So a test
file's memory and most of its time go to the front end loading the program, not to running it.

Peak RSS (kB) from `/usr/bin/time -v`, wave 14o branch (+5,520 lines) against main:

| file | branch | main | difference |
|---|---|---|---|
| searchCycle_test | 4,249,180 | 4,171,452 | +77,728 |
| explain_test | 4,250,804 | 4,173,932 | +76,872 |
| tables_test | 4,251,860 | 4,175,716 | +76,144 |
| imports only | 4,198,112 | 4,151,272 | +46,840 |
| imports + catalog bootstrap | 4,198,288 | 4,151,844 | +46,444 |

That is about 10.9 kB of RSS per source line. When the default `--max-mem` was 4096 MiB, main's
catalog tests ran at 99.5% of it. Adding a few thousand lines killed 54 of 272 files (exit 137)
before any test ran. We raised the cap to 8 GiB (`tests/unit/loup-test.toml`, c26872f).

## Effect

A full unit run (`--jobs 2`) now takes many hours: about 54 catalog files at ~25 minutes of loading
each, and memory caps parallelism (64 GB, 4 cores). The cost grows with the program, not with the tests.

## Asks

1. Is ~11 kB per source line expected for the interpreter's loaded program? Can it be reduced, or
   can modules a test never reaches be loaded lazily?
2. Could `loup test` cache a loaded module graph across test files in one run (or on disk, keyed
   by source hashes), so each file does not pay the full load again?
