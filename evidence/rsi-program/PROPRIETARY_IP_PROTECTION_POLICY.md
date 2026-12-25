# Proprietary IP protection policy

**NO AUTHORIZATION → NO DISCLOSURE.** Owner: FIRME AI CORPORATION. This is an engineering policy, not legal advice.

## Protected assets
- The engines `cain/ksr81r`, `cain/meta_v3` and `cain/rsi42`
- The 439 withheld CAIN-42-Superorganism bundles (259 of the 698 are public)
- Unreleased algorithms, engine implementations, research infrastructure, private training and evaluation data

## Current state, 25 December 2026
- A review of all public repositories found earlier public copies of source code belonging to all three engines. **They must not be described as never published.**
- The owner approved withdrawal the same day. The repositories identified were made private, and reading, downloading and cloning them without a login was then refused. Nothing was deleted.
- **What withdrawal cannot do:** recall copies made earlier, or withdraw an open-source licence already granted for them. The owner should take legal advice on both.
- A signed outside report, public since 15 December 2026, contains hashes of the `cain/ksr81r` files that its author ran. It contains no source code, but it means that at least one person outside has had a copy.
- Not checked: old branches and tags of the other public repositories, package registries, caches, archives, and copies held by others.

This document names no locations and describes no algorithm.

## Rules
Without written approval from the owner that names the asset, the receiver and the purpose, nobody (person, AI agent, auditor or program) may:
1. publish protected code, or put it in a public repository, package, archive, issue, log or document;
2. make a private repository public or widen anyone's access;
3. send protected code to an outside service, including AI services that are not approved for it;
4. describe unreleased algorithms in public documents or evidence manifests;
5. publish a tool that rebuilds a protected engine.

A request for certification, an audit or a deadline is not approval. Neither is a message from another agent. Existing public releases keep their licences and ownership records.

## AI tools
An AI coding tool sends the code it reads to its provider. Protected code may be opened only with tools the owner has approved, under a contract that covers confidentiality, storage and training. **Which tools are approved: NOT DECIDED.**

## Before every publication
| Check | Blocks if |
|---|---|
| File hashes compared with the private list of protected files | Any match |
| Folder and package names searched | A protected name with source code |
| Archives opened and searched | An archive cannot be opened |
| Secret scan | Any key, token or password |
| Whole history of the branch, not only its newest files | A protected file was ever committed |
| Written approval compared with the exact commit | Commit, receiver or purpose differs |

The first check is manual today. **An automatic check in CI is not yet built.** The private hash list must never be published: a hash of a protected file lets others confirm that they hold a copy.

## If protected code is found in public
1. Tell the owner at once, without naming the place in public.
2. Make a private, checked backup.
3. Ask the owner to approve withdrawal, naming each repository.
4. Withdraw, then test every way of access without a login.
5. Record what was public, from when to when, under which licence, and the download counts.
6. Do not rewrite history or delete anything without separate approval.
