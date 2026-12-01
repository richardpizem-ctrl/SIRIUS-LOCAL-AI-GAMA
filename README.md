# SIRIUS LOCAL AI GAMA

GAMA is the mobile runtime in the SIRIUS LOCAL AI project. Its Android debug app answers supported Slovak questions from local knowledge packs and displays the source of each stored fact. The runtime repository also contains components for structured events, Vision Flow and schoolwork reasoning.

| What | Version and status |
| --- | --- |
| Published runtime | [v3.4.0 release](https://github.com/richardpizem-ctrl/SIRIUS-LOCAL-AI-GAMA/releases/tag/v3.4.0) |
| Android test build on `main` | **0.1.5**, ARM64 debug test APK. Local JSON import, sourced answers and offline reading checked on Redmi 13C; see the current checkpoint. |
| BETA integration | Same-PC Windows consent bridge and local knowledge-pack import verified; direct Android-to-PC transport remains pending. |
| iOS | The mobile architecture includes iOS as a target. This guide provides a verified test path for Android. |

## Quick Start

1. Obtain the Android **0.1.5 initfix test APK** from the maintainer or follow the [build instructions](INSTALLATION.md).
2. Install it on an ARM64 Android phone, enable airplane mode and turn off Wi-Fi.
3. Open **SIRIUS GAMA**, enter **Pri akej teplote mrzne čistá voda?**, and tap **Opýtať sa**. Expect **0 °C** with USGS Water Science School as the source.
4. See the [English tester guide](docs/ANDROID-OFFLINE-TESTING.md) or [slovenský návod](docs/ANDROID-OFFLINE-TESTING-SK.md) for the full test cases and expected outcomes.

## Work checkpoint - 1 December 2026

The Android **0.1.5 test build** imports a local knowledge JSON after preview and approval, saves it in app-private storage and answers from it offline. The maintainer verified this path on Redmi 13C. The Windows panel uses the same contract and persistent import logic. Existing knowledge packs remain available.

See the [current checkpoint and next step](docs/WORK-CHECKPOINT-20261201.md), [exchange format](docs/KNOWLEDGE-EXCHANGE-SK.md) and [Android import details](docs/ANDROID-IMPORT-015-SK.md). **Next:** simplify receiving BETA knowledge to one action, preview and approval, without manual file copying or searching. This simplified transfer and encrypted mobile-PC transport are still planned.

## GAMA–BETA bridge preview — verified 28 November 2026

A Windows GAMA test panel queried the maintainer's updated BETA source installation on the **same PC**. After separate approvals to send the query and to release the result, GAMA displayed the local answer for `slnko` with the source label `BETA local KG`.

The preview uses an authenticated loopback bridge, a server-side device policy and request-bound approvals with a maximum lifetime of 60 seconds. Requests are bound to the entity, action, target, device and session. The server rechecks permissions before releasing a one-time result. Pairing authenticates possession of a local secret; it does not authenticate the human user.

Validation: **35 protocol tests and 26 HTTP/UI checks** passed in isolated copies. UI automation used programmed Yes/No choices; the maintainer then manually confirmed the successful `slnko` path in the installed applications. Rejection, expiry and replay protection have automated coverage. This does **not** establish Android-to-PC connectivity, LAN encryption, PIN/biometric verification or complete claim-level provenance.

See [the Slovak setup and consent guide](GAMA-BETA-SUHLAS-SK.md). Pairing files and operational data must remain local and are not committed.

## Documentation

| Topic | Start here |
| --- | --- |
| Architecture and code locations | [Architecture](GAMA_ARCHITECTURE.md), [folder structure](GAMA_FOLDER_STRUCTURE.md), [module map](GAMA_MODULE_MAP.md) |
| Runtime and input | [Runtime](GAMA_RUNTIME.md), [natural-language router](GAMA_NL_ROUTER.md) |
| Local content | [Knowledge packs](GAMA_KNOWLEDGE_PACKS.md), [knowledge graphs](GAMA_KNOWLEDGE_GRAPHS.md) |
| OCR and schoolwork | [Vision Engine](GAMA_VISION_ENGINE.md), [Schoolwork Mode](GAMA_SCHOOLWORK_MODE.md) |
| Security and contributions | [Security policy](SECURITY.md), [security tutorial](SECURITY_TUTORIAL.md), [Security Family](GAMA_SECURITY_FAMILY.md), [contributing](CONTRIBUTING.md), [code of conduct](CODE_OF_CONDUCT.md) |
| Project status | [Changelog](CHANGELOG.md), [roadmap](GAMA_ROADMAP.md), [project vision](GAMA_VISION.md), [historical milestone](GAMA_MILESTONE_3.0.0-PRE_SUMMARY.md) |

[BETA Windows Preview](https://github.com/richardpizem-ctrl/SIRIUS-LOCAL-AI-BETA) uses its own local knowledge graphs and offers optional web lookups through ENVOY with user approval. The [Android guide](docs/ANDROID-OFFLINE-TESTING.md#how-beta-and-envoy-fit-in) describes the proposed cross-device test; the Windows bridge result above does not close that work. Follow [issue #42](https://github.com/richardpizem-ctrl/SIRIUS-LOCAL-AI-GAMA/issues/42) for the broader integration work.

## Project identity and license

SIRIUS LOCAL AI GAMA is independent software. It has no connection to Hengbot's Sirius robot, the GAMA Simulation Platform, or similarly named hardware products. The project is distributed under the [MIT License](LICENSE).

