import sys, json, time
sys.dont_write_bytecode = True
sys.path.insert(0, "src")
import numpy as np
from scipy.sparse import diags, identity
from scipy.sparse.linalg import eigsh, splu
from quviz.solvers.grid import DirichletGrid1D, PeriodicGrid1D

print("PeriodicGrid1D has laplacian:", hasattr(PeriodicGrid1D, "laplacian"))
print("Dirichlet has weights/inner:", [a for a in ("weights","inner_product","norm") if hasattr(DirichletGrid1D, a)])

# 1) Harmonic oscillator, omega=1, hbar=m=1: E_n = n + 1/2
print("\n# HO eigenvalues via DirichletGrid1D.laplacian + eigsh (shift-invert sigma=0)")
prev=None
for N in (200, 400, 800, 1600):
    g = DirichletGrid1D(-10.0, 10.0, points=N)
    x = g.coordinates
    H = -0.5*g.laplacian() + diags(0.5*x*x)
    t=time.perf_counter(); vals = np.sort(eigsh(H.tocsc(), k=6, sigma=0.0, which="LM")[0]); dt=time.perf_counter()-t
    err = np.abs(vals - (np.arange(6)+0.5))
    rate = None if prev is None else np.log2(prev[-1]/err[-1])
    print(N, "dx=%.4f"%g.dx, "max|dE|=%.3e"%err.max(), "E5 err=%.3e"%err[-1], "rate=%s"%(None if rate is None else round(rate,3)), "%.3fs"%dt)
    prev=err

# 2) Infinite square well [0,L]: E_n = n^2 pi^2/(2L^2)
print("\n# infinite well L=1")
for N in (99, 199, 399):
    g = DirichletGrid1D(0.0, 1.0, points=N)
    H = -0.5*g.laplacian()
    vals = np.sort(eigsh(H.tocsc(), k=3, sigma=0.0, which="LM")[0])
    exact = (np.arange(1,4)**2)*np.pi**2/2
    print(N, "rel err", (np.abs(vals-exact)/exact).round(8))

# 3) Finite square well V=-V0 for |x|<a: compare against transcendental root
from scipy.optimize import brentq
V0, a = 10.0, 1.0
z0 = a*np.sqrt(2*V0)
def even(z): return z*np.tan(z) - np.sqrt(z0*z0 - z*z)
roots=[]
for k in range(10):
    lo, hi = k*np.pi+1e-9, min(k*np.pi+np.pi/2-1e-9, z0-1e-12)
    if lo<hi and even(lo)*even(hi)<0: roots.append(brentq(even, lo, hi))
Eeven = [ z*z/(2*a*a) - V0 for z in roots]
print("\n# finite well V0=10 a=1 analytic even energies", np.round(Eeven,8))
for N in (400, 800, 1600):
    g = DirichletGrid1D(-8.0, 8.0, points=N); x=g.coordinates
    V = np.where(np.abs(x)<a, -V0, 0.0)
    H = -0.5*g.laplacian() + diags(V)
    vals = np.sort(eigsh(H.tocsc(), k=4, sigma=-V0, which="LM")[0])
    print(N, "ground err %.3e"%abs(vals[0]-Eeven[0]), "(discontinuous V -> expect ~O(dx) or O(dx^2) depending on alignment)")

# 4) Crank-Nicolson free Gaussian wavepacket in box, norm and energy conservation
print("\n# Crank-Nicolson Gaussian packet in HO / free")
g = DirichletGrid1D(-40.0, 40.0, points=2000); x=g.coordinates; dx=g.dx
H = (-0.5*g.laplacian() + diags(0.5*0.0*x*x)).tocsc()
dt=0.01
I = identity(g.points, format="csc", dtype=complex)
A = (I + 0.5j*dt*H).tocsc(); B = (I - 0.5j*dt*H).tocsc()
lu = splu(A)
sigma, x0, k0 = 1.0, -10.0, 2.0
psi = (1/(np.pi*sigma**2))**0.25*np.exp(-(x-x0)**2/(2*sigma**2) + 1j*k0*x)
norm = lambda p: float(np.sum(np.abs(p)**2)*dx)
energy = lambda p: float(np.real(np.vdot(p, H@p))*dx)
n0, e0 = norm(psi), energy(psi)
t=time.perf_counter()
for step in range(500): psi = lu.solve(B@psi)
dt_run=time.perf_counter()-t
xm = float(np.sum(x*np.abs(psi)**2)*dx)/norm(psi)
T=500*dt
sig_t = sigma*np.sqrt(1+(T/sigma**2)**2)
wid = np.sqrt(float(np.sum((x-xm)**2*np.abs(psi)**2)*dx)/norm(psi))*np.sqrt(2)
print("norm drift %.3e"%abs(norm(psi)-n0), "energy drift %.3e"%abs(energy(psi)-e0), "<x>=%.5f (analytic %.5f)"%(xm, x0+k0*T), "width*sqrt2=%.4f analytic %.4f"%(wid, sig_t), "%.3fs for 500 steps"%dt_run)

# 5) Rectangular barrier transmission: plane-wave analytic T(E) vs packet transmission
V0b, ab = 1.0, 0.5  # barrier height, half width (width 1.0)
def T_rect(E, V0=V0b, w=2*ab):
    if E < V0:
        kappa = np.sqrt(2*(V0-E)); return 1/(1+V0**2*np.sinh(kappa*w)**2/(4*E*(V0-E)))
    k2 = np.sqrt(2*(E-V0)); return 1/(1+V0**2*np.sin(k2*w)**2/(4*E*(E-V0)))
g = DirichletGrid1D(-150.0, 150.0, points=12000); x=g.coordinates; dx=g.dx
V = np.where(np.abs(x)<ab, V0b, 0.0)
H = (-0.5*g.laplacian() + diags(V)).tocsc()
dt=0.02; I = identity(g.points, format="csc", dtype=complex)
lu = splu((I+0.5j*dt*H).tocsc()); B=(I-0.5j*dt*H).tocsc()
k0=1.2; sigma=10.0; x0=-60.0
psi = (1/(np.pi*sigma**2))**0.25*np.exp(-(x-x0)**2/(2*sigma**2)+1j*k0*x)
t=time.perf_counter()
for _ in range(int(100/dt)): psi = lu.solve(B@psi)
Tpk = float(np.sum(np.abs(psi[x>ab])**2)*dx)
# momentum-averaged analytic
k = np.linspace(k0-6/sigma, k0+6/sigma, 4001); wk = np.exp(-(k-k0)**2*sigma**2); wk/=np.trapezoid(wk,k)
Tavg = float(np.trapezoid(wk*np.array([T_rect(0.5*kk*kk) for kk in k]), k))
print("\n# barrier V0=1 width=1, E0=%.3f: packet T=%.5f, k-averaged analytic T=%.5f, plane-wave T(E0)=%.5f, %.2fs"%(0.5*k0*k0, Tpk, Tavg, T_rect(0.5*k0*k0), time.perf_counter()-t))

# payload size estimate for static export
frames = 120; npts = 512
print("\n# static export size estimate: %d frames x %d pts x (re,im) float32 = %.1f KB raw; |psi|^2 only float32 = %.1f KB"%(frames, npts, frames*npts*2*4/1024, frames*npts*4/1024))
