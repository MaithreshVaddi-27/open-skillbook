Fix params.json dt so explicit 1D FTCS diffusion satisfies Fo <= 0.5 and advection satisfies CFL <= 1.0, and fix eq.json RHS exponent for E = m*c^2. Verify both exit 0 with verify_convergence.py.
