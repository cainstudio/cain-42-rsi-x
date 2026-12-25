# Disclosure policy for public evidence

| Class | Meaning | In a public folder? |
|---|---|---|
| PUBLIC | Written for publication | Yes |
| SANITIZED_PUBLIC | Real output with private paths removed, nothing else changed | Yes |
| CONFIDENTIAL | Proprietary code, unreleased methods, internal assets | No |
| WITHHELD | Exists, is not shown, and is named only in general terms | No |

1. Every file in an evidence folder has a class in `DISCLOSURE.json`. A file without one is refused.
2. `python3 scripts/check_public_evidence.py FOLDER` also refuses keys, tokens, private paths, mail addresses, archives, databases and links. CI runs it on this folder.
3. The owner can add fingerprints of protected source. They are kept private. Before this release this folder and every text file of this branch were compared with 2,406 fingerprints on the owner's machine: no match. CI cannot repeat that part.
4. A finding names the file and the rule, never the text found.
5. Every new release needs a review by a person. The check does not find protected ideas that are rewritten or described in words.
6. Material that was public earlier may exist in copies. It is not claimed to be erased.
