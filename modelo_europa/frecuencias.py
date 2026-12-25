"""Calibración de conteos enteros por frecuencia condicional con datos previos de la liga."""
import numpy as np

def estimate(mu,x,y):
    # Prior Poisson suavizado con los conteos de tasa previa comparable.
    # Cada fila de x fue pronosticada antes de conocer la fila correspondiente de y.
    mu=np.asarray(mu)
    k=np.arange(max(50,int(mu.max())+3))[:,None,None]
    p=np.maximum(mu,.001)
    mass=np.cumprod(np.where(k==0,np.exp(-p),p/np.maximum(1,k)),axis=0)
    if len(x):
        delta=(np.asarray(x)[:,None,:]-mu)/np.sqrt(.25+p)
        # Mezclar vecinos evitando tanto el memorizar frecuencias como una media global fija.
        w=np.exp(-.5*(delta/.42)**2)
        counts=np.zeros_like(mass)
        for i in range(2):
            for j in range(mu.shape[1]):
                counts[:,i,j]=np.bincount(np.asarray(y)[:,j].astype(int),weights=w[:,i,j],minlength=len(k))[:len(k)]
        smooth=(counts*.60+np.roll(counts,-1,axis=0)*.2+np.roll(counts,1,axis=0)*.2)
        smooth[0]+=.2*(counts[0]-counts[-1])
        smooth[-1]+=.2*(counts[-1]-counts[0])
        mass=mass*55+smooth
    mode=mass.argmax(0)
    # Mantener identidades del fútbol aun si las modas marginales difieren.
    mode[:,2]=np.minimum(mode[:,2],mode[:,1])
    mode[:,0]=np.minimum(mode[:,0],mode[:,2])
    mode[:,8]=np.minimum(mode[:,8],mode[:,1]-mode[:,2])
    mode[:,9]=mode[::-1,2]-mode[::-1,0]
    return mode
