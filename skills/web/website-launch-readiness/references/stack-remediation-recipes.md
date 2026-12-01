# Stack-Specific Launch Remediation Recipes

Adapt these verified baseline configurations to the project's actual stack and domains. Never copy third-party origins blindly into CSP—list only origins the site actually uses.

---

## 1. Security Headers Baseline

### Vercel (`vercel.json`)
```json
{
  "headers": [
    {
      "source": "/(.*)",
      "headers": [
        { "key": "Strict-Transport-Security", "value": "max-age=63072000; includeSubDomains" },
        { "key": "X-Content-Type-Options", "value": "nosniff" },
        { "key": "X-Frame-Options", "value": "DENY" },
        { "key": "Referrer-Policy", "value": "strict-origin-when-cross-origin" },
        { "key": "Permissions-Policy", "value": "camera=(), microphone=(), geolocation=()" }
      ]
    }
  ]
}
```

### Netlify / Cloudflare Pages (`public/_headers`)
```text
/*
  Strict-Transport-Security: max-age=63072000; includeSubDomains
  X-Content-Type-Options: nosniff
  X-Frame-Options: DENY
  Referrer-Policy: strict-origin-when-cross-origin
  Permissions-Policy: camera=(), microphone=(), geolocation=()
```

### Nginx (`server` block)
```nginx
add_header Strict-Transport-Security "max-age=63072000; includeSubDomains" always;
add_header X-Content-Type-Options "nosniff" always;
add_header X-Frame-Options "DENY" always;
add_header Referrer-Policy "strict-origin-when-cross-origin" always;
add_header Permissions-Policy "camera=(), microphone=(), geolocation=()" always;
```
*(Remember: `add_header` in a nested `location` block drops parent `add_header` directives in Nginx unless repeated.)*

---

## 2. True `404` & Preview `noindex` Guards

- **Next.js App Router:** Provide `app/not-found.tsx` (automatically returns HTTP `404`). Set `metadataBase` in root `app/layout.tsx` to `new URL(process.env.NEXT_PUBLIC_SITE_URL!)` so `og:image` and `canonical` always resolve to `https://`.
- **Preview / Staging `noindex`:** On Vercel preview deployments (`VERCEL_ENV !== "production"`), emit `X-Robots-Tag: noindex, nofollow` in middleware/headers so staging URLs never enter search indexes.
- **Static Hosts (Nginx):** Use `error_page 404 /404.html;` without `=200` so nonexistent routes return real HTTP `404` instead of soft-404 `200`.

---

## 3. Server-Side Turnstile Verification (Node / Edge Handler)
```js
const form = new URLSearchParams({
  secret: process.env.TURNSTILE_SECRET_KEY, // server-only env var
  response: tokenFromClient,
});
const verifyRes = await fetch("https://challenges.cloudflare.com/turnstile/v0/siteverify", {
  method: "POST",
  body: form,
});
const outcome = await verifyRes.json();
if (!outcome.success) {
  return new Response("Verification failed", { status: 400 });
}
```
