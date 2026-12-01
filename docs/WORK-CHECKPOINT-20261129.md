# GAMA work checkpoint — 29 November 2026

> Stav k 1. decembru 2026: lokálny import a offline čítanie boli overené na Redmi 13C. Ďalší bod je jednoduché „Prevziať poznatky z BETY“ bez ručného kopírovania a hľadania súborov. [Aktuálny prehľad](WORK-CHECKPOINT-20261201.md).

Start here when resuming work. The current priority is GAMA; BETA conversation work and MIDI integration remain separate workstreams.

## Implemented and checked

| Area | Evidence and scope |
| --- | --- |
| Android build | An isolated WSL build produced the 0.1.4 ARM64 debug APK successfully. Buildozer reused its existing isolated toolchain for the UI rebuild. |
| Installation | The maintainer updated GAMA on Redmi 13C using the APK transferred through the existing wireless Windows file connection. |
| Input visibility | The previous system-bar overlap occurred while typing. Android now has 48 dp top padding, visible system bars (`fullscreen = 0`) and Kivy `below_target` keyboard behavior. Maintainer screenshots show the whole input visible both with and without the keyboard. Other devices remain untested. |
| Local knowledge | Photosynthesis returns oxygen and sugars; freezing water returns 0 °C with the stored USGS source. The maintainer reported an offline answer. This does not establish offline behavior for all modules. |
| Existing consent protocol | 35 protocol tests passed again in the synchronized Android source copy, along with seven selected local queries, a dummy OCR smoke test and syntax checks of 139 Python files. Dummy OCR does not validate the physical camera. |
| Source updates | The maintainer applied the synchronization patch and then the two-file UI/version patch to the original WSL Android source only after isolated checks. |

The earlier same-PC Windows GAMA–BETA preview remains documented in the README: 35 protocol tests, 26 HTTP/UI checks and a manually approved `slnko` lookup. The Android app does **not** yet expose that bridge as a mobile-to-PC feature.

## APK identity

- Android package: `org.siriuslocalai.siriusgama`.
- Android app version: **0.1.4**; runtime release numbering remains separate.
- Maintainer's tested artifact filename: `SIRIUS-GAMA-0.1.4-ui-20261129-test.apk`.
- Standard Buildozer output filename: `siriusgama-0.1.4-arm64-v8a-debug.apk`.
- Tested artifact size: **21,923,918 bytes**.
- SHA-256: `5963b6d075bdcd04092df10ae23b2e56c7ff76817e92cb978380d392df91dfa6`.

ZIP integrity was checked and the packaged application payload was inspected for pairing files and signing keys; none were present. This was not a complete security audit. The checksum identifies the locally tested artifact, not a promise that future rebuilds are byte-identical. This source update does not publish a new binary release.

## Known limits

- The mobile knowledge base is still the small school/water demonstration packs. The phone's `čo je slnko?` query returned no answer. Do not add a dedicated program branch for each missing entity.
- No Android-to-PC transport, encrypted LAN link, mobile bridge approvals, approved persistent import or bulk BETA export is implemented by this UI fix.
- The existing HTTP bridge is loopback-only on one PC. It must not be exposed to a LAN simply by changing its bind address.
- Earlier Gradle deprecation/manifest warnings and already-applied SDL patch warnings did not prevent successful packaging; they remain warnings, not resolved issues.

## Next work, in order

Follow the [Slovak offline transfer plan](OFFLINE-TRANSFER-PLAN-SK.md): inspect existing BETA graph and GAMA PackManager formats, test a small harmless export/import, build authenticated encrypted local communication without internet, test permissions and request-bound consent, then approved storage and fully disconnected reuse. Only after that expand to bulk supported knowledge and data-pack updates without rebuilding APKs.

First use isolated source copies, record successes/failures/unverified behavior, then supply a standalone patch and exact PowerShell application commands. Preserve original working applications and pairing secrets. No imported LLM is part of this plan.

## Where to resume

- Android entry/layout: [`../main.py`](../main.py).
- Android packaging: [`../buildozer.spec`](../buildozer.spec).
- Knowledge queries and packs: [`../runtime_mobile/knowledge_packs/`](../runtime_mobile/knowledge_packs/).
- Existing protocol: [`../gama_bridge_protocol.py`](../gama_bridge_protocol.py), [`../runtime_mobile/envoy_client.py`](../runtime_mobile/envoy_client.py).
- Existing protocol tests: [`../tests/test_bridge_consent.py`](../tests/test_bridge_consent.py).
- Next acceptance criteria: [offline transfer plan](OFFLINE-TRANSFER-PLAN-SK.md).

Local workstation directories are tracked in the maintainer's private continuation index, not required for public builds. Keep the README and this checkpoint aligned with later implementation; plans must not be presented as completed features.
