# Stage25_4 Resource Boundary Report

Status: PARTIAL

## Enforced (demonstrated)
- Wall-clock: subprocess timeout terminated overrun (1s limit, sleep 10) — PASS.
- CPU seconds: RLIMIT_CPU (1s soft/hard) killed CPU-bound loop — PASS.
- File size: RLIMIT_FSIZE (1024 bytes) blocked larger write (OSError) — PASS.

## Not enforced / limited
- Process count: RLIMIT_NPROC(20) did not prevent spawning 50 processes in this environment — NOT_ENFORCED (environment-dependent).
- Memory (RSS/AS): NOT TESTED in this pass.
- Disk quota: NOT TESTED (filesystem quota not configured).
- Network egress isolation: NOT TESTED/NOT_ENFORCED (no namespace/firewall boundary applied).
- API/monetary spend: NOT APPLICABLE/NOT ENFORCED.

## Note
These are OS/process-level controls demonstrated in isolation. They are not yet wired as a canonical governed experiment launcher enforcing all categories for CAIN-42 campaign runs.
