import json
def r(x):
 y=x
 for _ in range(6): y=(y+x/y)/2
 return y
print(json.dumps([r(i+1) for i in range(50)]))