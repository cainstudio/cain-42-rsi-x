import sys, json, glob, copy
S='/root/stage20/repo/experiments/stage_20'; sys.dont_write_bytecode=True; sys.path[:0]=[S]
import closure19 as Z, matrix20 as M
C=json.load(open(S+'/prereg.json')); names=[q['name'] for q in C['contrasts']]
def world(fail=(),small=(),missing=()):
    d,c={}, {}
    for q in C['contrasts']:
        n=q['name']; c[n]={'diff':.02,'mean_a':.12,'mean_b':.1,'ci99':[.01,.03],'verdict':'SUPPORTED'}
        if n in fail: c[n].update(diff=0,ci99=[-.01,.01])
        if n in missing: c[n]={'a':q['a'],'b':q['b'],'verdict':'NOT EVALUABLE','missing':'x'}
    c['NULL AA-A']['ci99']=[-.01,.01]
    for g in C['families_of_tests'].values():
        for n in g: d[n]='NOT SUPPORTED' if n in fail else 'NOT EVALUABLE' if n in missing else 'SUPPORTED, BELOW SMALLEST EFFECT OF INTEREST' if n in small else 'SUPPORTED'
    comp={a:{'ops_per_lineage_relative_to_G0':1.} for a in 'CE'}
    return {'decisions':d,'contrasts':c,'compute':comp}
Q={'verdict':'QUALIFIED'}
K=dict.fromkeys(['first_order_g0_gain_ci99_above_0','engine_generated_motif_in_final_genomes','recalculation','reproduction','integrity','limitation_recorded_before_experiment','protocol_followed','publication'],True)
def show(t,**k):
    try:
        z=Z.verdicts(world(**k),Q,K); v=z['verdicts']; print(f"{t:34s} overall={z['overall']:17s} second={v['second_order_improvement'][:15]} compounding={v['sustained_compounding'][:15]} repeated={v['repeated_cycle']} public={[x for x in z['public_status_unchanged'] if 'SECOND' in x]}")
    except Exception as e: print(f"{t:34s} CRASH {type(e).__name__}: {e}")
show('all pass'); show('P2 fails',fail=['P2']); show('quarters 2-4 fail',fail=['QUARTER 2','QUARTER 3','QUARTER 4'])
show('only small later gens',small=[f'G{i}-G{i-1}' for i in range(2,9)]); show('P1 missing',missing=['P1']); show('P3 missing',missing=['P3']); show('P3 fails',fail=['P3'])
print('--- final snapshot against last incumbent')
for p in sorted(glob.glob('/root/stage20/work/pilot*/pilot_rep*.jsonl'))+['/root/stage20/work/m20.jsonl']:
    last={}
    for l in open(p):
        try: b=json.loads(l); b=b.get('body',b)
        except Exception: continue
        if b.get('type')=='metagen' and b['adopted'] is not None: last[b['arm'],b['rep']]=(b['gen'],b['used'])
        if b.get('type')=='final' and 'path' in b: print(p.split('/')[-2:],b['rep'],b['arm'],'cycles',b['metagens'],'adopted',b['adopted'],'used',b['used'],'S8 taken at',b['path'][8][0],'last adoption (gen,used)',last.get((b['arm'],b['rep'])),'<<< MISSED' if last.get((b['arm'],b['rep']),(0,0))[1]>b['path'][8][0] else '')
