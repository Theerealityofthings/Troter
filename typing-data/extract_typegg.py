
import gzip,orjson,sys,os,time,json
from array import array
import numpy as np
F={'LP':0,'LR':1,'LM':2,'LI':3,'LT':4,'RT':5,'RI':6,'RM':7,'RR':8,'RP':9}
def run(a):
    f,out=a; n=os.path.basename(f).rsplit('-',1)[0]
    if os.path.exists(f'{out}/{n}.json'): return n,0
    t0=time.time(); races=[]; lay={}
    R=array('I');DT=array('H');CH=array('H');RW=array('b');CL=array('b');FG=array('b');BS=array('b');FL=array('H');IX=array('i');EX=array('h')
    keys=set(); ops={}; bt={}; exs={}
    with gzip.open(f,'rb') as h:
        for l in h:
            r=orjson.loads(l); L=r['layout'] or {}; 
            j=lay.setdefault(L.get('id') or L.get('name'),L)
            ri=len(races)
            rc=r['race']
            races.append((L.get('id') or L.get('name'),rc.get('wpm') or 0,rc.get('accuracy') or 0,bool(r.get('decoded')),r.get('fingering'),L.get('altsMode'),bool(L.get('altsKnown')),str(L.get('unreliable') or ''),r.get('segment') if isinstance(r.get('segment'),(str,int)) else str(r.get('segment'))[:80],r.get('at')))
            if not r.get('decoded'): continue
            for k in r['keystrokes']:
                o=k.get('op'); ops[o]=ops.get(o,0)+1
                K=k.get('key'); fl=0
                if o=='type': fl|=1
                if k.get('ok'): fl|=2
                if k.get('kept'): fl|=4
                if K:
                    if len(keys)<400: keys.update(K)
                    fl|=8
                    if K.get('shifted'): fl|=16
                    if K.get('shift'): fl|=32
                    if K.get('held'): fl|=64
                    if K.get('magic'): fl|=128
                    if K.get('chord'): fl|=256
                    if K.get('alts'): fl|=512
                    if k.get('by')=='engine': fl|=1024
                    RW.append(round(4*K['row']) if K.get('row') is not None else -1); CL.append(round(4*K['col']) if K.get('col') is not None else -1); bt[str(K.get('base'))[:60]]=bt.get(str(K.get('base'))[:60],0)+1; exs.setdefault(str(sorted(K)),K)
                    FG.append(F.get(K.get('finger'),-1)); b=K.get('base'); BS.append(F.get(b,-1) if isinstance(b,str) else -1)
                else: RW.append(-1);CL.append(-1);FG.append(-1);BS.append(-1)
                if k.get('mod'): fl|=2048
                R.append(ri); d=k.get('dt'); DT.append(65535 if d is None or d<0 or d>65000 else int(d))
                c=k.get('ch') or ''; CH.append(min(ord(c),65535) if len(c)==1 else 0)
                FL.append(fl); i=k.get('i'); IX.append(-1 if i is None else i)
    np.savez(f'{out}/{n}.npz',race=np.array(R,'u4'),dt=np.array(DT,'u2'),ch=np.array(CH,'u2'),row=np.array(RW,'i1'),col=np.array(CL,'i1'),fin=np.array(FG,'i1'),base=np.array(BS,'i1'),fl=np.array(FL,'u2'),i=np.array(IX,'i4'))
    json.dump(dict(races=races,layouts=lay,ops=ops,bt=dict(sorted(bt.items(),key=lambda x:-x[1])[:40]),exs=exs,keys=sorted(keys),n=len(R)),open(f'{out}/{n}.json','w'))
    return n,time.time()-t0
if __name__=='__main__':
    import glob
    from multiprocessing import Pool
    fs=sorted(glob.glob(sys.argv[1]+'*.gz'),key=os.path.getsize)
    if sys.argv[3]=='small': fs=fs[:22]
    else: fs=fs[::-1]
    with Pool(2) as p:
        for x in p.imap_unordered(run,[(f,sys.argv[2]) for f in fs]): print(x,flush=True)
