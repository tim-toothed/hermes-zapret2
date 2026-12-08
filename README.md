# zapret2 operations skill

An agent skill for diagnosing network failures and selecting, testing and operating [zapret2](https://github.com/bol-van/zapret2) strategies.

## Contents

- `SKILL.md`: diagnosis, strategy selection, reversible trials and acceptance.
- `references/strategy-selection.md`: TCP handshake, TLS, UDP, fake-discard mechanisms, NAT constraints and experiment design.
- `references/nas-nfqueue-compatibility.md`: vendor Linux NAS and NFQUEUE compatibility checks.
- `references/tunnel-cutover.md`: controlled proxy/tunnel retirement and rollback verification.

## Installation

Clone this repository into your agent's skill directory as `zapret2-operations`. For Hermes, use the active profile's `skills/` directory. Load the skill before diagnosing a timeout or changing packet strategies.

This repository supplies instructions, not zapret2 binaries or an automatic installer. Obtain the engine from its official upstream, verify its release checksums and consult the manual shipped with that exact version.

## Scope and safety

Linux `nfqws2` operation is covered locally or over SSH from Windows. Windows-native packet interception is not covered. Appliance support depends on kernel modules and compatible firewall userspace extensions.

Installation does not imply activation. Trials require scoped interception, loop prevention, queue bypass, a deadline and exact cleanup. A successful queue bind or packet counter is not application acceptance. Complete IP or unconditional port blocks require a different route; desynchronization is not a universal bypass.

No network changes are made by installing this skill. No universal preset or successful bypass for a particular service is claimed.

## Attribution

Independent operational documentation by tim-toothed. Not affiliated with the zapret2 project. Upstream code and binaries are not bundled; upstream licensing applies to those separately obtained components. This documentation is MIT licensed.
