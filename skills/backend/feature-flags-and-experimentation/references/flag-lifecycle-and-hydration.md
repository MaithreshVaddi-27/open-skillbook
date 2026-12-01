# Flag Lifecycle, Safe Defaults & SSR Hydration

## 1. Flag Hygiene Rules That Prevent Tech Debt

1. **Wrap Evaluation Behind One Semantic Interface:** Never scatter raw SDK strings (`ldClient.variation("new-ui-v2-final", false)`) across 25 components. Expose typed accessors (`flags.isNewCheckoutEnabled(ctx)`) so retirement is one clean deletion/inline.
2. **Avoid Combinatorial Nesting:** Never nest `if flagA:` inside `if flagB:` inside `if flagC:` (testing `2^N` combinations silently guarantees untested production branches). Use coarse feature boundaries or strategy objects swapped at a single seam.
3. **Never Flip Temporary Flags Without Sunset Discipline:** Every `Release` or `Experiment` toggle must carry an owner and a clean removal trigger (e.g., `remove after 100% stable for 14 days`). When retiring, delete the old branch, tests for the old path, and the flag definition in the same PR.

---

## 2. SSR Consistency & Fail-Safe Defaults

- **Request-Scoped Snapshot:** Evaluate flags *once* at request ingress (`ctx.flags`) and pass that immutable snapshot through downstream services and template renders—if a flag changes mid-request, header and footer must not render conflicting versions.
- **Zero Hydration Flicker:** For SSR frameworks (Next.js/Remix/SvelteKit), evaluate non-sensitive UI flags on the server and serialize them into the initial HTML/hydration payload rather than calling an async flag API inside `useEffect()`.
- **Offline / Timeout Protection:** Every flag client needs cached local rules + an in-memory default fallback (`timeout <= 100ms–300ms`). Never block checkout or login waiting for a remote flag SaaS outage!
- **Auth/Billing Separation:** Entitlement checks belong in authorization middleware on the backend—client UI flags only hide or highlight controls, never enforce access boundaries.
