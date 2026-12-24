# Public release inventory (2026-12-24 UTC)

RSI-X GitHub `main` resolved anonymously to [`ed055ab317eed715204a4d91eb30a934d668e0c8`](https://github.com/cainstudio/cain-42-rsi-x/commit/ed055ab317eed715204a4d91eb30a934d668e0c8). Anonymous Git and GitHub API queries found **zero tags, releases or listed Actions artifacts** for that repository. `main` contains public Python research source, reports and a stdlib verifier; it does not contain `minimum-engine/`. The public `campaign-governed-rsi-stage17-independent-audit-2026-12-22` branch was `dd2822cd455eafd53d36bf2e22943068df656682`. Exact public refs are in `second_scan_evidence/public-rsi-refs.log`. The `verify.yml` and `independent-audit.yml` sources exist in the exact Git tree. GitHub also listed `evaluation-boundary.yml` as active metadata, but it is absent from the pinned `main` tree; the listing is not proof of runnable CI at that commit.

The frozen local RSI-X minimum development candidate `70e330c2023769f1142557c08f8beac813858a86` is not a public ref in this census; GitHub's anonymous exact commit query returned 422. The frozen Compounding candidate `9a32d6b9282e26d496f2e88f8330fe059fda3bd9` is not the public tag shown below. Neither frozen candidate was modified or published.

| Independently retrieved scoped companion | Verified release commit | Artifact/source comparison |
|---|---|---|
| [Budget Guard v0.1.0](https://github.com/cainstudio/cain42-budget-guard-core/releases/tag/v0.1.0) | `304295c881035b8fec8c46c0de664bb11b1e78b1` | Wheel and sdist match 2 module files |
| [Action Gate v0.2.0](https://github.com/cainstudio/cain42-action-gate-core/releases/tag/v0.2.0) | `23d9797ae130a39337d1c6ad97cdbbfde55f9f40` | Wheel and sdist match 5 module files |
| [Gate v0.1.0](https://github.com/cainstudio/cain42-gate/releases/tag/v0.1.0) | `1a344abb70644a7dda555c1620584c78000dd4fe` | Wheel and sdist match 2 module files |
| [Prompt Firewall v0.1.0](https://github.com/cainstudio/cain42-prompt-firewall-core/releases/tag/v0.1.0) | `da743292c8de702adeaa44a586240ea3b6a3257c` | Wheel and sdist match 2 module files |
| [Keystone v0.1.0](https://github.com/cainstudio/cain42-keystone/releases/tag/v0.1.0) | `daee56f1b3bafb67701a1e9f3f449aec538187f3` | Wheel and sdist match 4 module files |
| [Evidence Core v0.2.0](https://github.com/cainstudio/cain42-evidence-core/releases/tag/v0.2.0) | `25d35cf1638cd3815ee0f1c0bfc677b22e7af22d` | Wheel and sdist match 4 module files |
| [MCPGate v0.2.0](https://github.com/cainstudio/cain42-mcpgate-core/releases/tag/v0.2.0) | `05470f8398c96728fd24812ebcd08f8cc4844fc0` | Wheel and sdist match 9 module files; one release-tag test fails. Public `main` is `2b224f61205adc5bb2df675a14cbf7a1176e5b02`, not the tag. |
| [Compounding v1.0.0](https://github.com/cainstudio/cain-42-compounding-engine/releases/tag/v1.0.0) | `b012b5a0ccdfbd14aa5a17c614a31f80f93c7cf0` | Generated source archive matches all 13 tracked file bytes; no uploaded assets. Public `main` is `e40b8137199754c2fb89d8844d3c6d29c50f880c`. |

These are separate components, not installable RSI-X minimum engine releases. Only the audited latest scoped companion tags are asserted here; historical tag listings are not verification. `second_scan_evidence/asset-reproduction.jsonl` records exact archive hashes. Module byte equality is not a bit-for-bit rebuild of archives or proof of deployment. The seven Python packages declare no runtime dependencies; their `pyproject.toml` files declare Python 3.10+ and setuptools/wheel build requirements. Tests were executed from the tagged source with `PYTHONPATH=src`, not as an install or production smoke test. Compounding is stdlib-only research code, not an installed engine.

| Source-only inspection | Exact commit | Published scope |
|---|---|---|
| [RSE-3 inverse-CV study](https://github.com/cainstudio/cain42-rse-3-inverse-cv-study/tree/2985542a12c2ba4db7b94338df5a2a8884082d55) | `2985542a12c2ba4db7b94338df5a2a8884082d55` | Public verifier and raw artifacts; no listed release |
| [Superorganism v7](https://github.com/cainstudio/cain42-superorganism-v7-recursive-evolution/tree/54e996dd95f344f3448f94c522e35de928b97ece) | `54e996dd95f344f3448f94c522e35de928b97ece` | Current public manifest, 65 entries; no listed release |
