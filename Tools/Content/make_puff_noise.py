# Not in GDD (Karahan 23.12.2026) - T_PuffNoise for the clouds of AAegisPuffFX: R billow, G fine billow, B wisps, seamless.  python make_puff_noise.py Tools/Content/Textures/T_PuffNoise.png
import numpy as np, sys
N=512; r=np.random.default_rng(7)
def grid(n,s):
    g=r.random((n,n)); x=np.arange(N)/N*n; i=x.astype(int); f=x-i; f=f*f*(3-2*f); a=g[np.ix_(i%n,i%n)]; b=g[np.ix_(i%n,(i+1)%n)]; c=g[np.ix_((i+1)%n,i%n)]; d=g[np.ix_((i+1)%n,(i+1)%n)]
    return (a*(1-f)+b*f)*(1-f[:,None])+(c*(1-f)+d*f)*f[:,None]
def worley(n):
    p=(np.stack(np.meshgrid(np.arange(n),np.arange(n),indexing="ij"),-1)+r.random((n,n,2)))/n; y,x=np.meshgrid(np.arange(N)/N,np.arange(N)/N,indexing="ij"); best=np.full((N,N),9.0)
    for q in p.reshape(-1,2):
        dy=np.abs(y-q[0]); dx=np.abs(x-q[1]); dy=np.minimum(dy,1-dy); dx=np.minimum(dx,1-dx); best=np.minimum(best,dx*dx+dy*dy)
    return np.clip(np.sqrt(best)*n,0,1.2)/1.2
n01=lambda a:(a-a.min())/(a.max()-a.min())
b=(1-worley(5))*.5+(1-worley(10))*.28+(1-worley(21))*.14+grid(64,0)*.08; f=(1-worley(14))*.5+(1-worley(30))*.3+grid(90,0)*.2
w=sum(np.abs(grid(4*2**k,0)-.5)*2/2**k for k in range(5)); w=1-n01(w)
from PIL import Image
Image.fromarray((np.stack([n01(b),n01(f),w],-1)*255).astype(np.uint8)).save(sys.argv[1])
