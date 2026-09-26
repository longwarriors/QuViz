import sys; sys.dont_write_bytecode=True; sys.path.insert(0,"src")
import numpy as np
from scipy.sparse import diags, identity
from scipy.sparse.linalg import splu
from quviz.solvers.grid import DirichletGrid1D
g=DirichletGrid1D(-30,30,points=1500); x=g.coordinates; dx=g.dx
V=np.where(np.abs(x)<0.5,1.0,0.0)
H=(-0.5*g.laplacian()+diags(V)).tocsc(); dt=0.02
I=identity(g.points,format="csc",dtype=complex); lu=splu((I+0.5j*dt*H).tocsc()); B=(I-0.5j*dt*H).tocsc()
p=(1/np.pi)**0.25*np.exp(-(x+8)**2/2+1.2j*x)
worst=0; scale=0
for _ in range(300):
    q=lu.solve(B@p); m=0.5*(p+q)
    # edge current J_{i+1/2} = Im(conj(m_i) m_{i+1})/dx  (hbar=mass=1), zero-padded Dirichlet ends
    mp=np.concatenate(([0],m,[0]))
    J=np.imag(np.conj(mp[:-1])*mp[1:])/dx
    div=(J[1:]-J[:-1])/dx
    drho=(abs(q)**2-abs(p)**2)/dt
    worst=max(worst,np.max(abs(drho+div))); scale=max(scale,np.max(abs(drho)))
    p=q
print("discrete CN continuity max|drho/dt+divJ| = %.3e  vs max|drho/dt| = %.3e"%(worst,scale))
