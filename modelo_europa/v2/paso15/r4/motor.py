"""R4.1. Estado por goles y expulsiones de ambos lados. No usa etiquetas reales."""
import math
import numpy as np
from .ajuste import LENGTHS,require

VERSION="R4.1"
SIZE=100000
NG=24
NR=5
OFFSETS=np.r_[0,np.cumsum(LENGTHS).astype(int)[:-1]]
ag,ar,h,a=np.ogrid[:NR,:NR,:NG,:NG]
S=np.sign(h-a)+1
# ag es el número de rojas locales y ar el de visitantes.
D=np.sign(ar-ag)+1


def propagate(bases,red,params):
    """Uniformización de la cadena por tramos. Devuelve ambas distribuciones y masas en el borde."""
    mu=np.asarray(bases,dtype=float)
    require(mu.ndim==2 and mu.shape[1]==2 and mu.min()>0 and min(red)>=0,"Tasas inválidas")
    mass=np.zeros((len(mu),NR,NR,NG,NG))
    mass[:,0,0,0,0]=1
    marginals=[]
    for intensity,weight in zip(params.goal,params.red):
        lh=mu[:,0,None,None,None,None]*intensity[S,D]*(h<NG-1)
        la=mu[:,1,None,None,None,None]*intensity[2-S,2-D]*(a<NG-1)
        rh,ra=np.asarray(red)*weight
        total=lh+la+rh*(ag<NR-1)+ra*(ar<NR-1)
        rate=float(total.max())*1.00000001
        require(0<rate<100,"Intensidad fuera de dominio")
        stay=1-total/rate
        lh/=rate;la/=rate;rh/=rate;ra/=rate
        term=mass
        w=math.exp(-rate)
        out=w*mass
        summed=w
        for k in range(1,240):
            temp=term*stay
            temp[:,:,:,1:,:]+=term[:,:,:,:-1,:]*lh[:,:,:,:-1,:]
            temp[:,:,:,:,1:]+=term[:,:,:,:,:-1]*la[:,:,:,:,:-1]
            temp[:,1:]+=term[:,:-1]*rh
            temp[:,:,1:]+=term[:,:,:-1]*ra
            term=temp
            w*=rate/k
            out+=w*term
            summed+=w
            if k>rate and w<1e-16:break
        require(abs(summed-1)<1e-12,"Truncamiento temporal excesivo")
        mass=out
        marginals.append(mass[0].sum(axis=(0,1)))
    matrices=mass.sum(axis=(1,2))
    require(np.max(abs(matrices.sum(axis=(1,2))-1))<1e-11 and mass.min()>=0,"Masa inválida")
    border=float(1-mass[:,:-1,:-1,:-1,:-1].sum(axis=(1,2,3,4)).min())
    return matrices/matrices.sum(axis=(1,2),keepdims=True),np.array(marginals),border


def minute(u):
    """Los dos bloques añadidos se representan como 45+ y 90+, sin inventar su duración."""
    return "45+" if u==45 else "90+" if u==91 else str(u+1-int(u>45))


def simulate(mu,red,params,seed,size=SIZE,keep=5):
    """Muestreo exacto por tiempo de espera. Cada salto cambia las tasas del siguiente."""
    require(0<size<=SIZE and 0<=keep<=size,"Presupuesto de escenas")
    rng=np.random.default_rng(seed)
    x=np.zeros(size,dtype=np.int16);y=x.copy();r=x.copy();s=x.copy()
    traces=[[] for _ in range(keep)]
    count=np.zeros((4,92),dtype=np.int64)
    halves=[]
    for j,(intensity,weight) in enumerate(zip(params.goal,params.red)):
        active=np.arange(size)
        elapsed=0.
        left=x;right=y;cr=r;cs=s
        while active.size:
            goal=np.sign(left-right)+1
            adv=np.sign(cs-cr)+1
            local=mu[0]*intensity[goal,adv]*(left<NG-1)
            away=mu[1]*intensity[2-goal,2-adv]*(right<NG-1)
            rh=red[0]*weight*(cr<NR-1)
            total=local+away+rh+red[1]*weight*(cs<NR-1)
            when=elapsed+rng.exponential(size=len(active))/np.maximum(total,1e-100)
            mask=np.flatnonzero(when<1.)
            if not len(mask):break
            active=active[mask]
            elapsed=when[mask]
            v=rng.random(len(active))*total[mask]
            c1=local[mask]
            c2=c1+away[mask]
            kinds=(v>=c1).astype(np.int8)+(v>=c2)+(v>=c2+rh[mask])
            slots=OFFSETS[j]+(LENGTHS[j]*elapsed).astype(int)
            count+=np.bincount(kinds.astype(int)*92+slots,minlength=368).reshape(4,92)
            for kind,state in enumerate((x,y,r,s)):
                state[active[kinds==kind]]+=1
            for k in range(np.searchsorted(active,keep)):
                i=int(active[k])
                traces[i].append([minute(int(slots[k])),int(kinds[k]),int(x[i]),int(y[i]),int(r[i]),int(s[i])])
            left=x[active];right=y[active];cr=r[active];cs=s[active]
        if j==3:halves=[float(x.mean()),float(y.mean())]
    hist=np.bincount(x*NG+y,minlength=NG*NG).reshape(NG,NG)
    require(hist.sum()==size and np.array_equal(count.sum(axis=1),[z.sum() for z in (x,y,r,s)]),"Trayectoria inválida")
    finals=np.stack((x[:keep],y[:keep],r[:keep],s[:keep]),axis=1).tolist()
    require(all((t[-1][2:] if t else [0]*4)==f for t,f in zip(traces,finals)),"Final inconsistente")
    return hist.astype(np.int32),count.astype(np.int32),traces,halves
