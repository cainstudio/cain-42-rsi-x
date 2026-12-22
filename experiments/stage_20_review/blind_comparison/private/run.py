import sys,json,subprocess; S='/root/stage20-recheck/'; sys.dont_write_bytecode=True; sys.path[:0]=[S+'snapA']
import analysis19 as A,closure19 as Z; A.BOOT=20; key=json.load(open(S+'private/key.json')); out={}
K=dict.fromkeys(['first_order_g0_gain_ci99_above_0','engine_generated_motif_in_final_genomes','recalculation','reproduction','integrity','limitation_recorded_before_experiment','protocol_followed','publication'],True)
for c in sorted(key):
    p=S+f'shared_rows/{c}.jsonl'; res,dec,comp,_=A.main(p,S+f'private/{c}_res.json'); z=Z.verdicts({'contrasts':res,'decisions':dec,'compute':comp},{'verdict':'QUALIFIED'},K); subprocess.run(['/root/cain-e179x/venv/bin/python',S+'verdict2.py',S+'shared_rows/prereg.json',p,S+f'private/{c}_v2.json'],check=True,stdout=subprocess.DEVNULL); w=json.load(open(S+f'private/{c}_v2.json'))
    m={'SUPPORTED':'OK','SUPPORTED, BELOW SMALLEST EFFECT OF INTEREST':'SMALL','NOT SUPPORTED':'NO'}; bad=[n for n,x in dec.items() if m.get(x,x)!=w['contrasts'][n]['d']]
    v=z['verdicts']; out[c]={'overall':z['overall'],'transitions':z['transitions'],'verdicts':v,'decisions':dec}; print(c,key[c],'|',z['overall'],'| second',v['second_order_improvement'][:14],'v2',w['verdicts']['second_order'],'| compounding',v['sustained_compounding'][:14],'v2',w['verdicts']['compounding'],'| repeated',v['repeated_cycle'],'v2',w['verdicts']['repeated_cycle'],'| decision disagreements',bad)
json.dump(out,open(S+'private/expected.json','w'),indent=1)
