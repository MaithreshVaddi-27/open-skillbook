# Stability Bounds, Symplectic Integrators & Dimensions

## 1. Explicit Stability Numbers
- **Advection (`CFL`):** `|u| * dt / dx <= 1.0` (1D explicit upwind/Lax-Friedrichs).
- **Diffusion (Fourier `Fo`):** `alpha * dt / dx^2 <= 1 / (2 * dim)` for explicit FTCS.
- **Stiff ODEs:** Stiffness ratio `|lam_max| / |lam_min| > 100` calls for implicit `BDF`, `Radau`, or `Rosenbrock` solvers rather than explicit Forward Euler/RK4.
- **Hamiltonian Systems:** Prefer symplectic integrators (Velocity Verlet, Leapfrog, Gauss-Legendre) over RK4 to keep energy error bounded over long horizons.

## 2. Rational Dimensional Homogeneity (`dimensions` JSON)
Represent SI exponents `[M, L, T, I, Theta, N, J]` as strings/ints/rationals (e.g. `"1/2"` for square-root scaling):
```json
{
  "lhs": {"M": 1, "L": 2, "T": -2},
  "rhs_terms": [{"name": "mc", "M": 1, "L": 1, "T": -1}]
}
```
Using `fractions.Fraction` eliminates floating-point rounding bugs in fractional exponents (like Kolmogorov `L^(2/3)` or Reynolds scaling).
