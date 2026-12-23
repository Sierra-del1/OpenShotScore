"""SPL free-throw gap experiment. Requires extract.py output in current directory.
Run python analyze.py. No player or trial outcomes enter any predictors.
"""
import numpy as np, pandas as pd
from scipy.interpolate import CubicSpline, PchipInterpolator
from pathlib import Path
from itertools import product
from collections import Counter
import sys
a=np.load('cache.npy')
m=pd.read_csv('manifest.csv')
b=a[:,:,0]
v=a[:,:,1:].reshape(len(m),240,2,11,3)
w=np.linalg.norm(b[:,:,None]-v[:,:,:,2,:],axis=-1).min(axis=2)
def anchor(threshold):
    z=b[:,:,2]; dz=np.diff(z,axis=1)
    ok=(w[:,:-2]<=threshold)&(w[:,1:-1]>threshold)&(w[:,2:]>threshold)&(z[:,1:-1]>=1.55)&(dz[:,:-1]*m.hz.values[:,None]>1)&(dz[:,1:]>0)
    return np.where(ok,np.arange(1,239),-1).max(1),ok.sum(1)
def angles(d):
    p=d[...,0,:]-d[...,1,:];q=d[...,2,:]-d[...,1,:]
    return np.rad2deg(np.arctan2(np.linalg.norm(np.cross(p,q),axis=-1),np.sum(p*q,axis=-1)))
def peak(t,f,k):
    # array has time from -2/3 through +4/15 seconds, indexed relative to anchor
    pos=np.arange(round(f/6),round(f*23/30)+1)
    vel=(t[:,pos+k]-t[:,pos-k])*f/(2*k)
    return pos[vel.argmax(1)],vel.max(1)
def predict(d,positions):
    N=len(d); start=positions[0];end=positions[-1]
    x=np.r_[start-4:start,end+1:end+5]
    observed=d[:,x,:3,:]
    assert np.isfinite(observed).all()
    r=np.linspace(0,1,len(positions)+2)[None,1:-1,None]
    li=observed[:,3:4,1,:]*(1-r)+observed[:,4:5,1,:]*r
    ph=PchipInterpolator(x,observed[:,:,1,:],axis=1)(positions)
    cs=CubicSpline(x,observed,axis=1,bc_type='natural')(positions)
    inp=d[:,positions][:,:,[0,2],:]-cs[:,:,[0,2],:]
    return li,ph,cs[:,:,1,:],inp
def assemble(rate,th):
    idx,num=anchor(th)
    use=np.where((idx>0)&(m.hz.values==rate))[0]
    rel=np.arange(-round(rate*2/3),round(rate*4/15)+1)
    grid=idx[use,None]+rel
    assert grid.min()>=0 and grid.max()<240
    d=v[use[:,None],grid,1,:6,:]
    assert np.isfinite(d).all()
    return use,idx[use],num[use],d
def full(rate,th,l,location):
    ids,anc,n,d=assemble(rate,th)
    f=rate; k=int(f//30)
    length=l*k;mid=round(f*2/3)+round(location*f/1000)
    positions=np.arange(mid-length//2,mid+length//2)
    p=d[:,positions,1,:].copy()
    clean=d.copy();clean[:,positions,1,:]=np.nan
    li,ph,cs,inp=predict(clean,positions)
    assert np.isfinite(inp).all() and np.isfinite(cs).all()
    return dict(ids=ids,anc=anc,n=n,d=d,pos=positions,truth=p,li=li,ph=ph,cs=cs,x=inp)
def getpred(row,coefs):
    cs=row['cs']; u=row['x'][:,:,0];v=row['x'][:,:,1]
    return {'Linear':row['li'],'PCHIP':row['ph'],'Spline':cs,
            'Shoulder':cs+coefs[:,0,None,None]*u,
            'Wrist':cs+coefs[:,1,None,None]*v,
            'Paired':cs+coefs[:,2,None,None]*u+coefs[:,3,None,None]*v}
def fit(rows,l):
    # equal weight to each of the other four players. Each trial has the same number of masks per duration.
    pid=m.player.values[rows[0]['ids']]
    X=np.concatenate([d['x'].swapaxes(2,3).reshape(len(pid),-1,2) for d in rows],axis=1)
    Y=np.concatenate([(d['truth']-d['cs']).reshape(len(pid),-1) for d in rows],axis=1)
    G=[];C=[];players=sorted(set(pid))
    for p in players:
        x=X[pid==p].reshape(-1,2);y=Y[pid==p].ravel()
        G.append(x.T@x/len(y));C.append(x.T@y/len(y))
    out=[]
    for i,p in enumerate(players):
        G0=np.sum(np.delete(G,i,axis=0),axis=0);C0=np.sum(np.delete(C,i,axis=0),axis=0)
        out.append([p,l,*list(C0/np.diag(G0)),*list(np.linalg.solve(G0,C0))])
    return out
def evaluate(row,hz,th,l,offset,weights):
    d=row['d'];pos=row['pos'];ids=row['ids'];rate=hz;k=rate//30
    cp=np.array([weights[m.player.iloc[i],l] for i in ids])
    a0=angles(d[:,:,:3]);kn=angles(d[:,:,3:])
    p0,v0=peak(a0,rate,k);pk,_=peak(kn,rate,k);p02,_=peak(a0,rate,2*k)
    result=[]
    for name,est in getpred(row,cp).items():
        rec=d.copy();rec[:,pos,1]=est
        ang=angles(rec[:,:,:3]);p1,v1=peak(ang,rate,k);p12,_=peak(ang,rate,2*k)
        err=1000*np.linalg.norm(est-row['truth'],axis=-1)
        e=np.abs(ang[:,pos]-a0[:,pos])
        diff=p1-p0
        result.append(pd.DataFrame(dict(row_id=ids,player=m.player.values[ids],trial=m.trial.values[ids],hz=rate,threshold=th,
            anchor=row['anc'],crossings=row['n'],offset=offset,duration=l*1000/30,frames=len(pos),method=name,
            position_mm=err.mean(axis=1),max_mm=err.max(axis=1),angle_deg=e.mean(axis=1),ref_lag_ms=(p0-pk)*1000/rate,
            ref_peak_offset_ms=(p0-round(rate*2/3))*1000/rate,peak_delta_ms=1000*diff/rate,
            timing_ms=1000*np.abs(diff)/rate,shift50=(np.abs(diff)*1000>=50*rate).astype(int),
            wide_ms=1000*np.abs(p12-p02)/rate,speed_deg_s=np.abs(v1-v0))))
    return pd.concat(result,ignore_index=True)
def make():
    weights=[]
    for l in (2,4,6):
        pieces=[full(60,.32,l,o) for o in (-400,-100,0)]
        weights+=fit(pieces,l)
    pd.DataFrame(weights,columns=['held_out','units30','shoulder_only','wrist_only','shoulder','wrist']).to_csv('weights.csv',index=False)
    lookup={(p,l):c for p,l,*c in weights}
    results=[]
    for th in (.32,.28,.36):
        anc,n=anchor(th)
        print(th,Counter(n))
        for hz,l,offset in product([60,30],[2,4,6],[-400,-100,0]):
            row=full(hz,th,l,offset)
            results.append(evaluate(row,hz,th,l,offset,lookup))
    df=pd.concat(results,ignore_index=True)
    df.to_csv('trials.csv.gz',index=False,float_format='%.10g',compression={'method':'gzip','mtime':0})
    print(len(df))
    cols=['position_mm','angle_deg','timing_ms','shift50','wide_ms','speed_deg_s']
    g=df.groupby(['threshold','hz','player','offset','duration','method'])[cols].mean().reset_index()
    g.to_csv('player_cells.csv',index=False)
    print(g[g.threshold==.32].groupby(['hz','method'])[cols].mean().round(4).to_string())
    print(g[(g.threshold==.32)&(g.hz==60)].groupby(['offset','method'])[cols].mean().round(3).to_string())
    print(g[(g.threshold==.32)&(g.hz==60)].groupby(['duration','method'])[cols].mean().round(3).to_string())
if __name__=='__main__':make()
