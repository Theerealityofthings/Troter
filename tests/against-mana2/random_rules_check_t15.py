exec(open('/tmp/why15.py').read().split("r=json.load")[0])
import random,time; Z.d=d; Z.geo=geo; Z.S=S; Z.C=C; import collections
nwp=[]; tot=collections.Counter(); random.seed(int(sys.argv[1]) if len(sys.argv)>1 else 1); J=json.load(open('/tmp/t15/starts.json')); T=d.RAW; bad=wr=0; nr=no=0
LL=sorted(d.LETTERS); RC=sorted(d.RULECH-{' '})
def dbg(i,x,ru,rw,raw):
    I=d.keyinfo(rw); ks=d.transform_t3(ru,I,raw); _,h=d.t3_emissions(ru,raw); got,_=verify.simulate(ks,h,ru,I); k=next((j for j in range(min(len(got),len(raw))) if got[j]!=raw[j]),len(got)); print(i,x[0],repr(raw[max(0,k-12):k+4]),'->',repr(got[max(0,k-12):k+4]))
    y=raw[k-1].lower() if k else ''; xx=raw[k-2].lower(); full=d.a2_full(ru); print('   ',{q:{a:b for a,b in ru[q].items() if (a[-1] if q!='adapt' else a[0])==y} for q in('magic','mswap','magic2')},'swaps',[c for cx,c in d.cycles(ru['adapt'],1) if cx[0]==y],'two',[(cx,c) for cx,c in d.cycles(ru['adapt2'],2) if cx==(xx,y)],'full',{a:b for a,b in full.items() if a[:2]==(xx,y)},'chiral',ru['cswap'])
for i in range(120):
    r=random.choice(J); ru=S.unclean(r['rules']); rw=r['rows']; t3=dict(Z.CFG,**r['mir']); t3['mode']=random.choice(['own','opp']); t3['m']=[t3['m'][0],random.choice([t3['m'][1],'@'])]; d.T3=t3; geo.set_board18('flat',Z.HALF,Z.HALF)
    for _ in range(70):
        p=random.randrange(len(T)-9); c=T[p:p+2]; o=T[p+2:p+2+random.randint(1,5)]; a,b=random.sample(RC,2); e=random.choice(sorted(d.RULECH)); f=random.sample(LL,3)
        q=random.choice([('magic2',c[0],c[1],o),('magic',c[1],o),('adapt',e,a,b),('adapt2',c[0],c[1],a,b),('mswap',e if e!=' ' else 'b',a,b),('rot',e,*f),('rot',c[1],*f)])
        if all(ch in d.RULECH for ch in c+o) and ' ' not in o[:-1] and (len(o)>1 or o!=' '):
            u=d.apply(ru,q)
            if d.within_budget(u): ru=u
        if random.random()<.1: ru=random.choice(d._removals(ru))[1]; assert d.within_budget(ru)
    for x in random.sample(Z.word_pairs(rw,ru),60):
        if Z.valid(ru,x): ru=d.apply(ru,x)
    for _ in range(12):
        c=random.sample(LL,1)[0]; u=d.apply(ru,('adapt',random.choice([' ',c]),*random.sample([q for q in LL if q!=c],2)))
        if d.within_budget(u): ru=u
    nwp.append(len(ru['wpair'])); assert not d.wpair_drop(ru)
    ru=S.unclean(json.loads(json.dumps(S.clean(ru)))); t=Z  # (as saved and read back)
    Z.d=d; Z.S=S; z=Z.tidy(S.clean(ru),S.unclean(dict(Z.E,shiftp=ru['shiftp']))); assert z['adapt']==ru['adapt'],'tidy'; ntid=0 if z['wpair']==ru['wpair'] else print('tidy wpair differs',len(z['wpair']),len(ru['wpair']))
    nr+=sum(len(c)==3 for _,c in d.cycles(ru['adapt'],1)); no+=len(d.a2_full(ru))-len(ru['adapt2'])
    a=random.randrange(6000000); raw=d.RAW_CASE[a:a+120000]; raw=raw if i%5 else raw.upper(); I=d.keyinfo(rw); g=[]
    for f in(True,False):
        d.FAST=f; d._EMIT_CACHE.clear(); g.append((d.transform_t3(ru,I,raw),bytes(d.t3_emissions(ru,raw)[1]),d._emit_entry(ru,raw)[4]))
    d.FAST=True
    if g[0]!=g[1]: bad+=1; print('DIFF',i)
    x=verify.check(rw,ru,raw); tot.update(x[2])
    nm=d.write_corpus(ru,I,0); d.FAST=True; p=d.flow(I,nm); d.FAST=False; q_=d.flow(I,nm) if i<4 else p; d.FAST=True; assert p==q_,(p,q_)
    if x[0]: wr+=1; dbg(i,x,ru,rw,raw)
print('sets 120, C differs',bad,'typing wrong in',wr,'| three-key swaps',nr,'overrides',no)

print('word pairs per set',nwp[:12],dict(tot))
