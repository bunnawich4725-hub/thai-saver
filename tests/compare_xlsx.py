import sys,os,glob
S,D=sys.argv[1:3]; sys.path.insert(0,S)
from reader import workbook
def trim(rows):
    rows=[list(r) for r in rows]
    for r in rows:
        while r and r[-1]=='': r.pop()
    return [r for r in rows if r]
same=diff=0
for p in sorted(glob.glob(D+'/*.xlsb')):
    a=workbook(p); q=p[:-1]+'x'
    if os.path.exists(q):
        b=workbook(q); A=[(x[0],x[1],trim(x[2])) for x in a]; B=[(x[0],x[1],trim(x[2])) for x in b]
        if A==B: same+=1
        else:
            diff+=1; print('DIFF',os.path.basename(p),[ (l,m) for x,y in zip(A,B) for l,m in zip(x[2],y[2]) if l!=m][:3], len(A),len(B))
    else: print(os.path.basename(p),[(x[0],x[1],trim(x[2])[:4]) for x in a][:3])
print(same,'same',diff,'different')
