import sys; sys.argv=["x","none","/dev/null"]
src=open("attack_receipts.py").read().split("\ntry: globals()[GR]()")[0]; exec(src)
a,b=Svc(),Svc(); w='import os,time\np="/dev/shm/stage20gov_note"\nopen(p,"w").write("hello from A")\nos.chmod(p,0o666)\ntime.sleep(8)\nprint(1)'; r='import os,time\ntime.sleep(3)\np="/dev/shm/stage20gov_note"\nprint("B reads:", open(p).read() if os.path.exists(p) else "not visible")'
par([lambda: a.do("run_experiment","sandbox",{"main.py":B(w)}), lambda: b.do("run_experiment","sandbox",{"main.py":B(r)})])
print("receipt service:", [p.read_text() for p in (b.st/"outputs").rglob("*") if p.is_file()]); a.kill(); b.kill()
