import sys,json,hashlib,os,tempfile; from pathlib import Path
sys.dont_write_bytecode=True; S='/root/stage20-recheck/anon1/experiments/stage_20'; sys.path[:0]=[S,S+'/src',S+'/beacon']
import checks19 as K, inspect, drand19 as D
print(inspect.signature(K.beacons_ok)); print(inspect.getsource(K.beacons_ok))
