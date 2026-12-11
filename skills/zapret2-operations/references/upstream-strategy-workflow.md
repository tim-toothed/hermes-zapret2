# Upstream strategy workflow

## Evidence base

This workflow was reconciled with `bol-van/zapret2` commit `a66be83a3175df71c3475c7c4777ce65701bb146`.

Read the installed copies before operating because `master` changes:

- `docs/manual.md`
- `docs/readme.md`
- `blockcheck2.sh`
- `blockcheck2.d/standard/*.sh`
- `lua/zapret-lib.lua`
- `lua/zapret-antidpi.lua`

Record the installed commit with every result. An upstream example is a candidate for that revision, not a timeless preset.

## What upstream establishes

- nfqws2 strategies are ordered Lua functions. There are no fixed desync phases; each `--lua-desync` instance sees changes made by earlier instances.
- `--payload` filters should be explicit. They filter in C before Lua and prevent a strategy from acting on the wrong payload.
- Kernel interception should discard unrelated traffic early. Use connection packet limits, mark exclusion and `queue ... bypass`.
- A direct fake must contain a server-discard mechanism. Otherwise false application data can reach the peer and break the connection.
- `blockcheck2` results are candidates. Its short curl transaction does not replace the real application operation.

## Ordered discovery matrix

Use the smallest matrix relevant to the observed failure. Within a family, keep upstream's current order and positions rather than inventing a broad preset.

### Plain HTTP request reached the queue

1. `multisplit` and `multidisorder` with `method+2`, `midsld`, then `method+2,midsld`.
2. Sequence-overlap variants when ordinary splitting fails.
3. Fake families with a verified discard mechanism.
4. Fake plus split only when neither component succeeds alone.

### TLS ClientHello reached the queue

1. `multisplit`, then `multidisorder`.
2. Current upstream positions: `2`, `1`, `sniext+1`, `sniext+4`, `host+1`, `midsld`, `1,midsld`, `1,midsld,1220`, then the extended marker set from `20-multi.sh`.
3. Sequence overlap from `23-seqovl.sh` when ordinary split/disorder fails.
4. Fake families from `25-fake.sh` with TTL/autottl or a current TCP fooling method.
5. Fake plus split from `50-fake-multi.sh` only when standalone split and standalone fake do not succeed.
6. Add the upstream `wssize` pre-step only in the branches where its tests explicitly retry with it.

Do not promote every successful position. Prefer the least complex candidate that survives repeated application tests.

### SYN leaves and no SYN-ACK returns

1. Prove the SYN entered the intended queue and preserve the route and destination.
2. Compare another already-authorized egress when available.
3. Test `syndata` without a TLS/HTTP payload filter. Current upstream tests plain `syndata`, a short `0x1603` blob, and modified default HTTP/TLS blobs.
4. Upstream also combines `syndata` with `multisplit` or `multidisorder`, because a connection can need both handshake and ClientHello treatment. Evaluate the stages separately first, then combine only when each observed failure requires it.
5. Do not use client-side TLS splitting to explain a missing SYN-ACK. Avoid `synack` on NATed clients. `synack_split` is a server-side outgoing SYN-ACK technique.

### QUIC Initial reached the queue

1. Confirm the request is actually QUIC/HTTP3 and begin with a fresh connection.
2. Current upstream tests a protocol-appropriate fake with repeats `1`, `2`, `5`, `10`, `20`.
3. It separately tests IPv6 extension-header fooling and UDP IP fragmentation positions `8`, `16`, `32`, `64`.
4. TCP split/disorder and TCP fooling do not apply to UDP.
5. Do not transfer QUIC candidates to an unknown UDP protocol. Identify and test that protocol independently.

## Scan modes and stopping

- Use a quick level to obtain a first candidate, then test that candidate on the original operation.
- Use standard/full coverage when the first candidate is unstable or when production requires multiple endpoints and address families.
- A forced scan intentionally continues after success and is useful for comparison, not as the default.
- Multiple attempts estimate stability; they do not cure a mismatched family.
- Stop expanding when the queue has no eligible packets, the public source IP is blocked, the destination is unavailable across independent paths, or the failure is already an HTTP/application response.

## Candidate ledger

Record one row per candidate outside the skill:

- upstream and installed commit;
- endpoint, IP family and resolved IP;
- client/server role and NAT position;
- firewall hook, queue number, mark and packet range;
- payload classification;
- exact ordered Lua instances;
- eligible/transformed packet evidence;
- untreated result and treated result;
- repeated real-operation result;
- cleanup result.

`timeout` with zero eligible packets means interception/profile failure. `timeout` after a proven transformation rejects that candidate for that operation. Any completed HTTP response establishes transport reachability and must be evaluated at the application layer.