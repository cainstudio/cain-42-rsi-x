# replays only the snapshot bookkeeping of meta19.meta_lineage with given per-cycle costs (cost of the controller in charge of each cycle)
def replay(T, costs, adopt):
    used=gen=0; nx=1; S8=None; inc=0
    while gen<len(costs) and used+costs[gen]<=T:
        c=costs[gen]; used+=c
        if gen in adopt: inc=gen+1
        gen+=1
        while nx<=8 and used>=nx*T/8-c/2:
            if nx==8: S8=(used,inc)
            nx+=1
    return S8 or (used,inc), (used,inc)
T=13200
print('constant 824  S8,last =',replay(T,[824]*40,{15}))
print('constant 412  S8,last =',replay(T,[412]*40,{31}))
print('1400 then 412 after the cycle-8 adoption, adopts again =',replay(T,[1400]*9+[412]*20,{8,9}))
print('1000 then 300 =',replay(T,[1000]*13+[300]*9,{12}), replay(T,[950]*13+[300]*9,{12,13,14}))
# random search for share of schedules affected, if one late adoption changes the cost
import random; r=random.Random(1); n=bad=0
for _ in range(20000):
    a,b=r.uniform(400,1700),r.uniform(400,1700); k=r.randrange(1,34); ad={i for i in range(40) if r.random()<.2}|{k-1}
    s,l=replay(T,[a]*k+[b]*40,ad); n+=1; bad+=s[1]!=l[1]
print('share of random schedules where C is not the last adopted improver:',bad/n)
