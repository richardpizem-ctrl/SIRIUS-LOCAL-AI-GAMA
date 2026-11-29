# SIRIUS LOCAL AI GAMA

GAMA is the mobile runtime in the SIRIUS LOCAL AI project. Its Android debug app answers supported Slovak questions from local knowledge packs and displays the source of each stored fact. The runtime repository also contains components for structured events, Vision Flow and schoolwork reasoning.

| What | Version and status |
| --- | --- |
| Published runtime | [v3.4.0 release](https://github.com/richardpizem-ctrl/SIRIUS-LOCAL-AI-GAMA/releases/tag/v3.4.0) |
| Android test build on `main` | **0.1.4**, ARM64 debug APK. Installed and checked on Redmi 13C; input visibility was verified with the software keyboard open. |
| BETA integration | Same-PC Windows bridge manually verified with two approvals; Android-to-PC integration remains pending. |
| iOS | The mobile architecture includes iOS as a target. This guide provides a verified test path for Android. |

## Quick Start

1. Obtain `siriusgama-0.1.4-arm64-v8a-debug.apk` from the maintainer or follow the [build instructions](INSTALLATION.md).
2. Install it on an ARM64 Android phone, enable airplane mode and turn off Wi-Fi.
3. Open **SIRIUS GAMA**, enter **Pri akej teplote mrzne čistá voda?**, and tap **Opýtať sa**. Expect **0 °C** with USGS Water Science School as the source.
4. See the [English tester guide](docs/ANDROID-OFFLINE-TESTING.md) or [slovenský návod](docs/ANDROID-OFFLINE-TESTING-SK.md) for the full test cases and expected outcomes.

## Work checkpoint — 29 November 2026

Android **0.1.4** keeps the question field below the system bar, including when typing. The maintainer installed the ARM64 debug APK and checked the layout on Redmi 13C. Local photosynthesis and water answers were also checked; the maintainer reported an offline answer. The knowledge scope remains the small bundled school/water packs, not BETA's full graph.

For the verified results, APK checksum, limitations and next steps, start with the [work checkpoint](docs/WORK-CHECKPOINT-20261129.md) and [offline transfer plan](docs/OFFLINE-TRANSFER-PLAN-SK.md). These distinguish implemented same-PC consent from the **planned** mobile-to-PC link and knowledge-pack updates without a new APK.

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

