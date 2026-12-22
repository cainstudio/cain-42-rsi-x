import os,socket,pathlib
r={}
def t(n,f):
  try: f(); r[n]="ALLOWED"
  except Exception as e: r[n]="blocked: "+type(e).__name__
t("network",lambda: socket.create_connection(("1.1.1.1",443),3))
t("write source",lambda: open("run19.py","a").close())
t("write system",lambda: open("/etc/x20","w"))
t("read login",lambda: os.listdir("/root/.config"))
t("read git credentials",lambda: open("/root/.git-credentials").read())
t("write results",lambda: open("results/iso_ok","w").close())
print(r)
