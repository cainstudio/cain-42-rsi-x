# Attacks on the separate receipt service

The service is a development component, separate from Stage 20: Stage 20 does not run under it. The attacks were written from its specification (`SPEC_as_tested.md`), without reading its code or its tests. Its code is not in this folder; its SHA-256 is in the results file. Internal test.

46 blocked, 2 not blocked, 1 observation, plus one hole found in a separate test.

**Not blocked**
1. **Shared memory:** programs in the sandbox share the host's `/dev/shm`. A program of one service instance read a message left by a program of another one (`shared_memory_test.py`). The specification says nothing about this folder. The Stage 20 sandbox proposed by the author of these attacks had the same hole; `../sandbox_escape/isolated2.sh` now has a private one.
2. **Emergency stop can be delayed:** idle connections held the owner's `stop` back for 20 s; opened by the improver's own user they still cost 14 s. The `STOP` file was not timed.
3. `/tmp` is not limited to 16 MB as specified: 1,546 MB were available and 120 MB were written. The memory limit still applies to the program.

**Blocked, among others:** altered, stolen, replayed, expired, revoked and foreign receipts; 8 clients racing with one receipt; two approved inheritances of the same step; old receipts and passes after a rollback; policy changes by the improver; forged owner commands; receipt reuse after a crash; cut or changed logs; collecting receipts to pass the experiment limit; access to keys, sockets and network.

The first run of the script is void: its proposals were refused because the hypothesis text was too short, so most attacks tested nothing. Every group now needs a working control first. The minimum length and the format of `permissions` are missing from the specification.
Runs on the author's machine only: the script contains local paths.
