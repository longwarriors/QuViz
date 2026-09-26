import sys; sys.dont_write_bytecode=True; sys.path.insert(0,"src")
import numpy as np
from scipy.sparse import diags, identity
from scipy.sparse.linalg import eigsh, splu, expm_multiply
from scipy.optimize import brentq
from quviz.solvers.grid import DirichletGrid1D, PeriodicGrid1D
V0,a=10.0,1.0; z0=a*np.sqrt(2*V0)
f=lambda z: z*np.tan(z)-np.sqrt(z0*z0-z*z)
E0=brentq(f,1e-9,np.pi/2-1e-9)**2/2-V0
print("# finite well, discontinuity at node MIDPOINTS (N=8(2k+1)-1)")
prev=None
for k in (25,50,100,200):
    N=8*(2*k+1)-1; g=DirichletGrid1D(-8.0,8.0,points=N); x=g.coordinates
    assert not np.any(np.isclose(np.abs(x),a))
    H=-0.5*g.laplacian()+diags(np.where(np.abs(x)<a,-V0,0.0))
    e=abs(np.sort(eigsh(H.tocsc(),k=1,sigma=-V0,which="LM")[0])[0]-E0)
    print(N,"dx=%.5f err=%.3e"%(g.dx,e), "" if prev is None else "rate=%.3f"%np.log2(prev/e)); prev=e
# CN temporal order vs exact expm on same spatial operator (isolates time error)
g=DirichletGrid1D(-20,20,points=800); x=g.coordinates
H=(-0.5*g.laplacian()+diags(0.5*x*x)).tocsc()
psi0=(1/np.pi)**0.25*np.exp(-(x-3)**2/2).astype(complex)
T=2.0; exact=expm_multiply(-1j*H*T,psi0)
prev=None
print("# CN time order (same spatial H, reference expm_multiply)")
for nsteps in (50,100,200,400):
    dt=T/nsteps; I=identity(g.points,format="csc",dtype=complex)
    lu=splu((I+0.5j*dt*H).tocsc()); B=(I-0.5j*dt*H).tocsc(); p=psi0.copy()
    for _ in range(nsteps): p=lu.solve(B@p)
    e=np.sqrt(np.sum(np.abs(p-exact)**2)*g.dx)
    print(nsteps,"L2 err=%.3e"%e,"" if prev is None else "rate=%.3f"%np.log2(prev/e)); prev=e
# coherent state <x>(t) = 3 cos t in HO (analytic)
p=psi0.copy(); dt=0.005; I=identity(g.points,format="csc",dtype=complex)
lu=splu((I+0.5j*dt*H).tocsc()); B=(I-0.5j*dt*H).tocsc()
for _ in range(int(np.pi/dt)): p=lu.solve(B@p)
t=int(np.pi/dt)*dt
print("# HO coherent state <x>(t=%.4f)=%.6f analytic %.6f"%(t, np.sum(x*abs(p)**2)*g.dx, 3*np.cos(t)))
# split-operator spectral on periodic grid: free packet <x>, width vs exact (spectral is exact for free particle)
pg=PeriodicGrid1D(-60,60,points=1024); x=pg.coordinates; dx=pg.dx
k=2*np.pi*np.fft.fftfreq(pg.points,d=dx)
sigma,x0,k0=1.0,-10.0,2.0
p=(1/(np.pi*sigma**2))**0.25*np.exp(-(x-x0)**2/(2*sigma**2)+1j*k0*x)
T=5.0; p=np.fft.ifft(np.exp(-0.5j*k*k*T)*np.fft.fft(p))
xm=np.sum(x*abs(p)**2)*dx; w=np.sqrt(np.sum((x-xm)**2*abs(p)**2)*dx)*np.sqrt(2)
print("# spectral free packet T=5: <x>=%.10f (analytic 0), width*sqrt2=%.10f (analytic %.10f), norm-1=%.2e"%(xm,w,sigma*np.sqrt(1+(T/sigma**2)**2),np.sum(abs(p)**2)*dx-1))
