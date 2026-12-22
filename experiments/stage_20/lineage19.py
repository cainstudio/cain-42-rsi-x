"""Per-generation lineage from raw, hash-verified training ledgers. usage: lineage19.py OUT.md OUT.json LEDGER..."""
import hashlib, json, sys; from pathlib import Path; from collections import Counter
def chain(p):
    prev = "GENESIS"; out = []
    for l in open(p):
        r = json.loads(l); b = r["body"]; assert b["prev"] == prev and hashlib.sha256(json.dumps(b, sort_keys=True).encode()).hexdigest() == r["hash"], p; prev = r["hash"]; out.append((r["hash"], b))
    return out
def main(md, js, paths):
    A = []; T = Counter(); V = Counter(); L = ["# Generation lineage", "", "Extracted from hash-chained ledgers. An *adopted* row is one generation of the improver. Rejected candidates stay in the ledgers.", ""]
    for p in paths:
        C = chain(p); hdr = C[0][1]; fin = {b["arm"]: b for _, b in C if b["type"] == "final"}
        for arm in [a for a in ("SELF", "FROZEN", "TUNED", "DRIFT", "TRANS_SELF", "TRANS_G0", "TRANS_MID", "NEXT_SELF", "NEXT_MID", "NEXT_G0", *sorted(a for a in fin if a.startswith("no"))) if a in fin]:
            n = 0; L += [f"## Replicate {hdr['rep']}, arm {arm}", "", f"Parent of generation 1: frozen G0. Budget {hdr['max_runs']:.3g} runs per replicate, grant `{hdr.get('grant_sha256','-')[:12]}`.", "", "| Cycle | Limitation hypothesis (learned group weights) | Candidates | Gate results: group, fresh gain vs parent, lower bound | Adopted change (inherited by all later generations) | Child genome |", "|---|---|---|---|---|---|"]
            for h, b in C:
                if b["type"] != "metagen" or b["arm"] != arm: continue
                w = b["hypothesis_weights"]; G = ("proposal", "vocab", "alloc", "gate", "rule", "library"); a = b["adopted"]; T["candidates"] += len(b["candidates"]); T["screen_positive"] += sum(c["screen"] > 0 for c in b["candidates"]); T["refined"] += sum(c["refine"] is not None for c in b["candidates"]); T["gated"] += len(b["gates"]); T["adopted"] += a is not None
                for c in b["candidates"]: V["tried " + c["group"]] += 1
                ch = "none: all rejected"
                if a is not None: n += 1; ch = json.dumps(b["candidates"][a]["diff"]); V["adopted " + b["candidates"][a]["group"]] += 1; A.append({"rep": b["rep"], "arm": arm, "cycle": b["gen"], "generation": n, "group": b["candidates"][a]["group"], "change": b["candidates"][a]["diff"], "gain_vs_parent": next(g["val"] for g in b["gates"] if g["cand"] == a), "genome": b["candidates"][a]["genome"], "ledger_hash": h})
                L.append(f"| {b['gen']} | {', '.join(f'{x} {y:.2f}' for x, y in sorted(zip(G, w), key=lambda z: -z[1])[:2])} | {len(b['candidates'])} | {'; '.join(f'{g['group']} {g['val']:+.4f} ({g['lb']:+.4f})' for g in b['gates'])} | {ch.replace('|', '/')} | {b['candidates'][a]['genome'] if a is not None else '-'} |")
            L += ["", f"Generations adopted: {n}. Lineages used: {fin[arm]['used']} of {fin[arm]['T']}. Runs {fin[arm]['runs']:.4g}, node operations {fin[arm]['ops']:.4g}.", ""]
        L += [f"Control NONMETA (same total compute, no improver search): best solver `{json.dumps(fin['NONMETA']['solver'])}`, development score {fin['NONMETA']['dev_score']:.4f}.", ""]
    PM = []
    for p in paths:
        C = chain(p); hdr = C[0][1]
        for f in (b for _, b in C if b["type"] == "final" and b["arm"] != "NONMETA"):
            G = [b for _, b in C if b["type"] == "metagen" and b["arm"] == f["arm"]]; ad = [b for b in G if b["adopted"] is not None]; ref = [c["refine"] for b in G for c in b["candidates"] if c["refine"] is not None]; val = [next(g["val"] for g in b["gates"] if g["cand"] == b["adopted"]) for b in ad]
            back = 0; seen = {}          # a gene that an adopted edit sets back to its G0 value
            for b in ad:
                for k, w in b["candidates"][b["adopted"]]["diff"].items():
                    if k in ("rule", "lib"): continue
                    seen.setdefault(k, w[0]); back += w[1] == seen[k]
            PM.append({"rep": f["rep"], "arm": f["arm"], "cycles": len(G), "adopted": len(ad), "adoptions_per_1000_lineages": 1000 * len(ad) / f["used"], "refined_positive_share": sum(x > 0 for x in ref) / max(1, len(ref)), "gated_candidates_adopted_share": len(ad) / max(1, sum(len(b["gates"]) for b in G)), "mean_validated_gain_of_adopted (selected, so biased upward)": sum(val) / len(val) if val else None, "genes_reverted_to_G0": back, "lineages_used": f["used"], "solver_runs": f["runs"], "node_operations": f["ops"]})
    L[4:4] = ["## Improvement process per training run", "", "| Rep | Arm | Cycles | Adopted | Adoptions per 1,000 lineages | Refined candidates with gain > 0 | Gated candidates adopted | Genes set back to G0 | Runs | Node operations |", "|---|---|---|---|---|---|---|---|---|---|"] + [f"| {m['rep']} | {m['arm']} | {m['cycles']} | {m['adopted']} | {m['adoptions_per_1000_lineages']:.2f} | {m['refined_positive_share']:.2f} | {m['gated_candidates_adopted_share']:.2f} | {m['genes_reverted_to_G0']} | {m['solver_runs']:.3g} | {m['node_operations']:.3g} |" for m in PM] + [""] + ["## Funnel, all replicates", "", "| Stage | Count |", "|---|---|"] + [f"| {k} | {v} |" for k, v in T.items()] + ["", "| Hypothesised limitation | Candidates tried | Adopted |", "|---|---|---|"] + [f"| {g} | {V['tried ' + g]} | {V['adopted ' + g]} |" for g in ("proposal", "vocab", "alloc", "gate", "rule", "library")] + [""]
    Path(md).write_text("\n".join(L) + "\n"); Path(js).write_text(json.dumps({"funnel": T, "by_group": V, "process": PM, "adopted": A}, indent=1)); print(dict(T), dict(V))
if __name__ == "__main__": main(sys.argv[1], sys.argv[2], sys.argv[3:])
