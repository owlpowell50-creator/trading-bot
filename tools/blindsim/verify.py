"""
verify.py - recompute the simulated accounts from their trades alone, and what holding SPY does under the 10% rule.

    python -m tools.blindsim.verify FOLDER/      (FOLDER holds data.pkl, key.json and state/)
"""
import pickle,json,difflib,sys,numpy as np
P=sys.argv[1].rstrip('/')+'/'
D=pickle.load(open(P+'data.pkl','rb')); K=json.load(open(P+'key.json'))
for n in('long','theme','day'):
    s=pickle.load(open(P+f'state/{n}.pkl','rb')); M=D['day' if n=='day' else 'daily']
    days=K['day_days' if n=='day' else 'days']; yr=M['year']
    eq={t:e for t,l,e in s['curve']}
    print('==',n,'life',s['life'],s['lives'] and [(x['why'],x['final']) for x in s['lives']],'trades',len(s['trades']),'costs',round(s['costs']),'reviews',len(s['reviews']),days[M['first']],days[max(eq)])
    prev=150000; low=9
    for y in range(6):
        ks=[t for t in sorted(eq) if yr[t]==y]; e=[eq[t] for t in ks]; low=min(e)/prev-1
        print(y+2019,round((e[-1]/prev-1)*100,1),'worst vs year start',round(low*100,1),round(e[-1])); prev=e[-1]
    v=np.array([150000]+[eq[t] for t in sorted(eq)]); print('maxdd',round((v/np.maximum.accumulate(v)-1).min()*100,1),'sharpe',round(np.diff(np.log(v)).mean()/np.diff(np.log(v)).std()*252**.5,2))
    r=[x['text'] for x in s['reviews']]; sim=[difflib.SequenceMatcher(None,a,b,autojunk=False).ratio() for a,b in zip(r,r[1:])]
    print('review len',min(map(len,r)),sum(map(len,r))//len(r),'max similarity',round(max(sim),2),'min secs between',round(min(b['at']-a['at'] for a,b in zip(s['reviews'],s['reviews'][1:]))))
    # independent replay of the daily ledgers
    if n!='day':
        px=M['px']; cash=150000.;pos={};tr={}
        for t,l,i,d,c in s['trades']: tr.setdefault(t,[]).append((i,d,c))
        worst=0
        for t in range(M['first']+1,len(yr)):
            for i,u in pos.items():
                if u<0: cash+=u*px[i][t]*.005/252
            for i in list(pos):
                if M['assets'][i]['to']<=t: cash+=pos.pop(i)*px[i][t]*M['assets'][i]['payout']
            for i,d,c in tr.get(t,[]):
                a=M['assets'][i]; assert abs(c-abs(d)*(.0005 if a['kind']=='stock' else .0002))<.01 and a['from']<=t-1
                cash-=d+c; pos[i]=pos.get(i,0)+d/px[i][t]
            e=cash+sum(u*px[i][t] for i,u in pos.items()); worst=max(worst,abs(e-eq[t]))
        print('replay max difference $',round(worst,2))
        g=[]
    else:
        cash=150000.; pos={}; by={}
        for d,b,l,i,dol,p,w in s['trades']: by.setdefault(d,[]).append((b,i,dol,p,w))
        worst=0;bad=0
        for t in range(M['first'],len(yr)):
            pos={}
            for b,i,dol,p,w in by.get(t,[]):
                bar=M['bars'][i][t][b]; sl=.0001 if i.startswith('FUND') else .0002
                raw=p/(1+sl*(1 if dol>0 else -1)); 
                if not bar[2]*.9999<=raw<=bar[1]*1.0001 or (w=='order' and abs(raw/bar[0]-1)>1e-5): bad+=1
                u=dol/raw; cash-=u*p; pos[i]=pos.get(i,0)+u
            assert all(abs(u*100)<5 for u in pos.values()),pos
            worst=max(worst,abs(cash-eq[t]))
        print('replay max difference $',round(worst,2),'fills outside bar',bad)
inv={v:k for k,v in K['daily'].items()}; M=D['daily']; f=M['first']; yr=M['year']
def rule(p,sc=1.0):
    eq=base=150000.; deaths=[]; out=[]; k=f+1; hold=True; r=[p[t]/p[t-1]-1 for t in range(1,len(p))]
    skip=False; inj=150000
    t=f+1; units=eq/p[f+1]; 
    dead=False
    chain=1.;life0=150000.
    for t in range(f+2,len(p)):
        if dead: eq*=p[t]/p[t-1]; deaths.append((K['days'][t],round(eq))); chain*=eq/life0; eq=base=life0=150000.; inj+=150000; dead=False; continue
        eq*=p[t]/p[t-1]
        if eq<.9*base: dead=True
        elif t+1<len(p) and yr[t+1]!=yr[t]: base=eq
    return round(eq),deaths,round((chain*eq/life0-1)*100,1)
p=M['px'][inv['SPY']]
print('SPY hold',round(150000*p[-1]/p[f+1]*.9998)); 
v=np.array(p[f:]);print('SPY maxdd',(v/np.maximum.accumulate(v)-1).min())
for y in range(6):
    ks=[t for t in range(f,len(p)) if yr[t]==y]; b=p[f] if y==0 else p[ks[0]-1]; print(y+2019,round((p[ks[-1]]/b-1)*100,1),'low',round((min(p[t] for t in ks)/b-1)*100,1),end='; ')
print('\nSPY under rule',rule(p)); print('RSP',round(150000*M['px'][inv['RSP']][-1]/M['px'][inv['RSP']][f+1]),'BIL',round(150000*M['px'][inv['BIL']][-1]/M['px'][inv['BIL']][f+1]))
