---
name: zapret2-operations
description: Diagnose failures and operate zapret2 safely.
version: 1.1.0
author: tim-toothed, Hermes Agent
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [network, zapret2, dpi, diagnostics]
---

# zapret2 Operations

Diagnose a network failure before changing packet handling. Use the plugin for engine lifecycle and installed upstream files for strategy semantics. Keep experiments target-scoped and reversible.

## When to Use

Use when a service is unavailable at the network layer: DNS transport failure, TCP timeout/reset, missing SYN-ACK, TLS handshake timeout/reset, explicit zapret2 installation/update or strategy tuning.

Do not start strategy discovery for an HTTP application response such as `401`, `403`, `404` or `429`, invalid credentials, a confirmed service outage or a confirmed service outage. Source-IP filtering alone does not establish that all packet strategies fail. Any completed HTTP response means the service was reached for that attempt.

## Prerequisites

Resolve the authorized host, real public egress IP, existing zapret services and the process emitting the failing traffic. Keep credentials in the configured credential manager. Use `terminal` for host commands and `browser_exec` for rendered browser checks.

## Quick Decision Tree

1. Find the real public source IP. Exclude Tailscale, private, container and overlay addresses.
2. Open `https://cheburcheck.ru/check?target=<public-IP>` and wait up to 90 seconds for the dynamic scanner results to finish, not merely the initial verdict heading. Record received/total responses and verdict counts; if still running at the deadline, report partial coverage. This checks the source IP from external scanners, not the source-to-destination path. If it reports `ТСПУ блок` or an equivalent source-IP block, replace/add the hosting IP and repeat the original request. Record this as evidence of source-IP filtering; do not make IP replacement a mandatory prerequisite for an explicitly authorized bounded strategy trial.
3. Check current service status. A widespread incident belongs to service recovery.
4. Separate the failed stage:
   - DNS has no usable answer: compare the system resolver with an independent resolver and DoH.
   - SYN leaves, no SYN-ACK: inspect local OUTPUT/NAT/mark rules and the destination route, then destination ingress and reply routing when accessible. For owned infrastructure compare its public and independently verified internal entry using the same URL, hostname/SNI and certificate validation. An internal HTTP response with public TCP timeout localizes the public path/entry; it does not identify DPI. Only then consider a scoped zero-phase `syndata` trial when filtering remains a supported candidate.
   - TCP completes, ClientHello stalls/resets: test TLS split/disorder, then overlap/fake families.
   - QUIC Initial stalls: use QUIC-specific fake/fragment candidates.
   - TLS completes and HTTP responds: network reachability succeeded; handle status/path/auth separately.
   - Certificate validation fails: inspect hostname, chain, trust and clock.
5. Load [upstream strategy workflow](references/upstream-strategy-workflow.md) before constructing candidates.

Completion: one observed failure stage and relevant candidate family are identified, or a stop-condition is established.

## Engine Lifecycle

1. Run `hermes zapret2 status`.
2. If `installed` is false, run `hermes zapret2 install` from a root session. If true, use `hermes zapret2 update`; do not reinstall an existing engine.
3. Treat `already-installed` and `already-current` as successful no-change results.
4. Run status again and compare `source_revision`, `recorded_revision`, binary execution and pre-existing service state.
5. If application acceptance fails after an update, run `hermes zapret2 rollback` from a root session and repeat acceptance.

The plugin builds a candidate in a temporary directory before replacing the working binary/source. It does not create firewall hooks, strategy services or schedules.

## Procedure

### 1. Establish an untreated baseline

Keep hostname/SNI and certificate validation real. Record DNS answers, route/source address, TCP connect, TLS completion, HTTP status, redirects and total duration. Use the same URL, method, IP family and deadline for every comparison. Any completed HTTP response proves transport reachability for that attempt.

Completion: the untreated failure stage and route are recorded.

### 2. Verify interception before judging a strategy

Use a dedicated temporary queue and table/chain. Restrict it to the test process or exact destination/port, preserve mark exclusion, use `queue ... bypass`, and limit early connection packets. Load `zapret-lib.lua` before `zapret-antidpi.lua`. Add incoming capture only when autottl or a detector requires replies.

Check firewall counters, live queue binding, profile selection, payload classification and actual transformation. A queue counter alone does not establish that the Lua function acted.

Completion: eligible packets and transformation are proven, or the interception/profile defect is identified.

### 3. Run the smallest relevant upstream matrix

Follow [upstream strategy workflow](references/upstream-strategy-workflow.md). Start with one family and one dimension. Keep ordered Lua instances explicit because later instances see modifications from earlier ones.

Use installed `blockcheck2` for bounded candidate discovery. Inspect its current test modules and options first. A successful short curl test is a candidate only.

Completion: each attempted candidate has exact arguments, packet evidence and an outcome.

### 4. Validate the original operation

Compare treated and untreated controls. Confirm a candidate with at least three consecutive attempts through the real application. Then cover every resolved address family and endpoint used by that operation. Keep a benign control and verify unrelated traffic remains healthy.

Completion: the original operation succeeds repeatedly without control regressions.

### 5. Promote narrowly

Translate the accepted temporary hook into the existing service owner. Preserve exact payload, direction, mark, queue bypass, packet range and destination/host scope. Do not copy a discovery-wide hook into production. Keep one rollback and remove only temporary experiment objects.

Completion: service state, rules, binary revision and application result survive a fresh connection.

## Pitfalls

- TCP port 443 does not prove TLS or QUIC.
- A hostlist can exclude zero-phase traffic before hostname discovery; prefer exact-IP scope during that experiment.
- Combine `syndata` and ClientHello treatment only when evidence shows failures at both stages.
- Direct fakes need a server-discard mechanism. More repeats increase traffic and do not fix a wrong strategy family.
- Autottl depends on incoming TTL and can fail with asymmetric paths.
- Forced TLS versions, HEAD requests and blockcheck timeouts are diagnostic dimensions, not substitutes for the original operation.
- Browser success, API transport reachability and authenticated application success are separate results.

## Verification

Report these gates separately:

- plugin/engine installed or updated;
- interception and transformation proven;
- candidate passed repeated original operations;
- production hook promoted;
- temporary objects removed and rollback retained.

Keep the candidate ledger and incident observations outside the skill. Stop when a concrete external boundary is established or the user pauses the work; otherwise continue through the next discriminating step.
## Evidence before excluding treatment

Do not conclude that zapret2 cannot help solely from a TCP timeout, missing SYN-ACK or scanner verdict. When a trial is authorized, reproduce the complete known-working peer recipe, verify engine startup and eligible packet transformation, then compare the original operation. A failed trial rejects only its exact tested parameters and scope. Inspect engine errors before interpreting timeouts; queue counters alone are insufficient. Preserve unsuccessful outcomes honestly and do not promise universal recovery.
