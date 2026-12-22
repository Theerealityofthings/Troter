
import numpy as np, json, os, re
W=os.path.dirname(os.path.abspath(__file__))
OFF={0:0.0,1:0.25,2:0.75,3:0.0}
def load(n):
    z=np.load(W+f'/{n}.npz'); j=json.load(open(W+f'/{n}.json')); return {k:z[k] for k in z.files},j
def groups(n,a,j):
    """rows usable per race, and group id = layout name"""
    names=[];gi=np.full(len(j['races']),-1,int); spd=np.zeros(len(j['races']));ort=np.zeros(len(j['races']),bool)
    for r,x in enumerate(j['races']):
        L=j['layouts'].get(str(x[0]),{})
        if not x[3] or L.get('altsMode')=='many': continue
        nm=(L.get('name') or '?').lower()
        if nm not in names: names.append(nm)
        gi[r]=names.index(nm); spd[r]=x[1]; ort[r]=L.get('board')=='ortho'
    return names,gi,spd,ort
def flags(a):
    fl=a['fl']; ok=((fl&(1|4|8))==(1|4|8))&((fl&256)==0)&(a['fin']>=0)
    sh=(fl&(16|32|64))!=0
    r=a['race'];i=a['i']
    adj=np.zeros(len(r),bool)
    adj[1:]=ok[1:]&ok[:-1]&(r[1:]==r[:-1])&(i[1:]==i[:-1]+1)&~sh[1:]&~sh[:-1]&(a['dt'][1:]<=1500)&(a['dt'][1:]>0)
    return ok,sh,adj
