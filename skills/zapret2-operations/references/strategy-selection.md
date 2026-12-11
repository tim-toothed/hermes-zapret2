# Selecting and validating zapret2 strategies

## Sources and version

Use the installed `docs/manual.md`, `lua/zapret-antidpi.lua`, `lua/zapret-lib.lua` and `blockcheck2.d` as the executable contract. Compare current upstream when looking for fixes:
- https://github.com/bol-van/zapret2/blob/master/docs/manual.md
- https://github.com/bol-van/zapret2/tree/master/blockcheck2.d
- https://github.com/bol-van/zapret2/blob/master/lua/zapret-antidpi.lua

Record the installed commit/version; upstream master may describe unavailable functions. Never translate zapret1 flags to zapret2 by name alone. Check candidates with the installed engine's `--dry-run`, then establish actual packet processing and application behavior. Dry-run validates parameters only.

## Establish what can be treated

1. Record each resolved IP and address family. Pin an IP for controlled comparisons while preserving the original hostname/SNI and certificate validation (for curl use its supported `--resolve`). Then repeat ordinary DNS-selected requests to cover the real service. One working CDN address does not validate all returned addresses.
2. Separate TCP establishment, TLS negotiation, HTTP response and application operation. A missing SYN-ACK is compatible with routing/firewall loss, server rejection or filtering; it does not identify DPI.
3. Follow upstream's IP-block check: a complete IP or unconditional destination-port block cannot be bypassed by desync. If no handshake succeeds, inspect both ends and compare a working route before a strategy sweep. Zero-phase techniques are candidates only for handshake-sensitive inspection and suitable topology, not a generic cure for dropped SYNs.
4. Identify interception role: client/server, local/forwarded, pre/post-NAT, outer tunnel/inner stream. A NAS emitting UDP tunnel packets cannot directly split TLS hidden inside those packets. If the remote end never sends a packet, client interception cannot transform it.

## Choose a small relevant matrix

- **TCP/TLS segmentation:** start from installed upstream `multisplit`/`multidisorder` tests. Vary split positions within the actual ClientHello, including SNI markers when available. A position outside the captured/reassembled payload has no useful coverage. Handle multi-packet ClientHello using the engine's documented reassembly; keep its enabled state explicit.
- **Fake families:** choose a protocol-appropriate blob, then choose how the receiver will discard it. Separate that mechanism from splitting/reordering. Candidate discard mechanisms include TTL/autottl, deliberately invalid checksum (`badsum`), or TCP-specific sequence/timestamp/MD5 options documented by the installed version. A TCP-specific mechanism cannot be transferred to UDP. Do not send arbitrary valid false application data to a live peer.
- **TTL/autottl:** the fake must reach the inspecting device while expiring before the real peer. Fixed TTL requires path-specific evidence. Autottl estimates hop count from incoming TTL and assumes path symmetry/default initial TTL; it can fail under asymmetric routing. Capture required incoming packets and inspect the resulting TTL/fallback. No inbound traffic means no reliable automatic estimate.
- **UDP/QUIC:** use QUIC-specific initial-packet tests only for identified QUIC. For another UDP protocol inspect its initial payload and applicable upstream tests. `udplen` changes the real UDP payload: shrinking loses bytes and padding can violate framing or authentication. Require evidence that the protocol tolerates the modification; do not make `udplen` the default for an encrypted/authenticated tunnel. Start treatment before a fresh session; keepalive-only coverage cannot evaluate handshake strategies.
- **Handshake phase:** `syndata` modifies SYN with a blob; `synack` sends a fake SYN-ACK before SYN and upstream excludes NAT use; `synack_split` transforms outgoing SERVER SYN-ACK. Verify server-mode and payload/direction filters against installed Lua. Do not attach a TLS-ClientHello-only filter to these functions.
- **IP fragmentation:** distinguish it from TCP segmentation and UDP padding. Fragments can be discarded by routers/NAT/firewalls; Linux forwarded/post-NAT and conntrack/notrack requirements are topology-dependent. Use installed upstream recipes only after simpler candidates and preserve unrelated connection tracking.
- **HTTP versus TLS:** HTTP request/Host techniques need plaintext HTTP. TLS SNI techniques do not operate on ciphertext application requests. If hostname discovery is unavailable (including encrypted ClientHello or an unknown protocol), a hostlist may prevent the intended profile from matching; inspect actual classification before concluding failure.

Change one dimension at a time: family, position, fake-discard method, repeats, transport or hook. Do not start with a large combined preset. Add combinations only when their components and order are understood. More fake repeats increase traffic and are not an independent remedy for a wrong family.

## Mandatory branch when SYN leaves and SYN-ACK does not return

Do not stop at “TLS has not started, so TLS splitting cannot help.” That statement only excludes payload strategies that require ClientHello. Continue through this branch unless the operator paused the task or a concrete authorization boundary prevents a temporary target-scoped hook.

1. Preserve the observed destination IP, port, route and packet capture. Repeat the same connection from any already-authorized independent egress that is available to the agent. Do not demand that the operator provide another connection before checking existing controllers, fleet nodes or retained fallback transports. Completion: the result is classified as path-specific or shared across the checked paths.
2. Inspect the installed `syndata` implementation and manual. Confirm that it accepts SYN without a TLS payload classifier, determine its default blob and available `blob`/`tls_mod`/fooling arguments, and validate the intended arguments with the installed engine. Upstream `syndata` replaces each SYN with a SYN carrying the chosen blob, handles SYN retransmissions, and cuts off after the first non-SYN packet. Completion: the candidate matches the installed revision.
3. Create a temporary dedicated NFQUEUE hook matching only **local output to the exact destination IP and TCP port**. Keep `queue ... bypass`, preserve mark exclusions and SSH/control traffic, and install an EXIT trap that removes only this table/chain and terminates only the trial engine. Do not intercept all TCP/443, do not enable a service, and do not persist rules during discovery. Completion: the ruleset shows only the intended destination scope.
4. Start `nfqws2` with the installed Lua libraries and a `syndata` profile that has no TLS/HTTP payload filter. Use the upstream/default 16-zero-byte payload as the first controlled candidate unless the installed manual or upstream test for that revision specifies a better SYN payload; test other reviewed blobs one at a time. Avoid `synack` behind NAT. Completion: the queue is bound and the engine reports eligible SYN processing.
5. Issue a fresh connection using the original hostname and pinned IP so SNI and certificate validation remain real if TCP begins working. Capture SYN/SYN-ACK and record the NFQUEUE rule counter plus bounded engine diagnostics. Completion is one of: SYN never reached the queue; SYN was transformed but no SYN-ACK returned; SYN-ACK returned and TLS/HTTP advanced; or the engine failed.
6. Clean the temporary hook and process after every candidate, then verify their absence. If `syndata` changes the result, repeat it before considering persistence. If it does not, continue only with other zero-phase candidates supported by the installed upstream tests and topology. Report an external routing/provider boundary only after the applicable zero-phase matrix has been exercised with proven queue coverage, or after an independent path shows the same unconditional IP/port failure.

This branch never authorizes production-wide interception. Its purpose is to prevent a pre-TLS timeout from being mistaken for the end of zapret2 applicability while keeping the experiment reversible and destination-scoped.

## Verify the processing path

- Preserve mark exclusions and queue bypass. On stripped appliance iptables, userspace extension libraries and kernel modules are separate prerequisites; engine startup alone does not establish a usable hook.
- Check firewall counters, live queue binding and bounded engine diagnostics for profile selection, payload classification and actual transformation. Many Lua functions default to known payloads; explicitly inspect what `unknown`, `all`, direction and range mean in the installed implementation.
- Inspect offload/GSO/GRO effects only when capture or counters show missing/oversized traffic. A sender-side bad checksum can be a capture-offload artifact; do not disable hardware features globally or call every such packet malformed.
- Include incoming hooks when autottl or a success detector needs reply packets. Inspect generated packet egress when policy routing is present; the engine's documented bind-fix options may be relevant but require a measured route mismatch.
- Compare fresh sessions with identical URL/method, TLS settings, endpoint, proxy choice and adequate deadline. Use repeated untreated/treated controls; include a benign control operation. Do not replace real HTTPS with HEAD or forced TLS and call it equivalent.
- Keep a compact external ledger: candidate/source revision, endpoint/role, parameters/hooks, eligible packets and transformations, application outcome, cleanup. Distinguish no eligible packets, engine failure, transport timeout and application rejection.

## Discovery and acceptance

Use the installed `blockcheck2` and its actual test families/options for bounded discovery. Its successful curl test yields a candidate; repeat the real browser/API/tunnel operation. If blockcheck assumes public TCP 443 or a supported UDP protocol, do not claim it covers a custom port or proprietary tunnel without adaptation and evidence.

Use `circular` only with a tested candidate set and a detector appropriate to the protocol. It cycles supplied strategies; auto-hostlist learns which hosts need treatment. Neither mechanism invents strategies. A short JSON API response may be smaller than a byte-count success threshold; define success from the actual operation and avoid endless rotation of a working short-response connection.

Promote a candidate only after repeated real operations succeed and control traffic remains healthy. Retain the previous route and exact cleanup until cutover acceptance. Stop broadening desync experiments when evidence establishes routing failure or an unconditional IP/port block; report that boundary and use an authorized alternate transport rather than claiming a universal bypass.
