#!/usr/bin/env python3
"""preflight_probe.py: Zero-dependency static + passive HTTP/TLS website pre-launch probe.

Designed for cross-agent portability (Python 3.10+ standard library only).
Never exploits, brute-forces, submits forms, or prints raw secret values.
"""

from __future__ import annotations

import argparse
import http.client
import ipaddress
import json
import os
import re
import socket
import ssl
import sys
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass, field
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib import error as urlerror
from urllib import parse as urlparse
from urllib import request as urlrequest

VERSION = "1.0.0"
USER_AGENT = f"website-launch-readiness-probe/{VERSION} (passive-audit)"
MAX_HTML_BYTES = 2_000_000
MAX_REPO_FILES = 5_000
MAX_FILE_BYTES = 1_000_000
REQUEST_TIMEOUT = 10

SKIP_DIRS = {
    ".git",
    "node_modules",
    ".next",
    ".nuxt",
    ".svelte-kit",
    ".astro",
    "dist",
    "build",
    "out",
    ".venv",
    "venv",
    "__pycache__",
    "coverage",
}

TEXT_EXTENSIONS = {
    ".html", ".htm", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs",
    ".vue", ".svelte", ".astro", ".json", ".yaml", ".yml", ".toml",
    ".xml", ".txt", ".md", ".css", ".scss", ".py", ".rb", ".php",
}

SECRET_PATTERNS: dict[str, tuple[re.Pattern[str], str, str]] = {
    "stripe-live-secret": (
        re.compile(r"\b[sr]k_live_[0-9A-Za-z]{20,}\b"),
        "P0",
        "Live Stripe secret/restricted key found; move server-side and rotate immediately.",
    ),
    "stripe-webhook-secret": (
        re.compile(r"\bwhsec_[0-9A-Za-z]{24,}\b"),
        "P0",
        "Stripe webhook signing secret found; move server-side and rotate.",
    ),
    "stripe-test-secret": (
        re.compile(r"\b[sr]k_test_[0-9A-Za-z]{20,}\b"),
        "P1",
        "Stripe test secret key found in code/bundle; ensure production uses server-side live keys.",
    ),
    "anthropic-key": (
        re.compile(r"\bsk-ant-[A-Za-z0-9_-]{32,}\b"),
        "P0",
        "Anthropic API key exposed; move server-side and revoke.",
    ),
    "openai-key": (
        re.compile(r"\bsk-(?:proj|svcacct|admin)-[A-Za-z0-9_-]{30,}\b|\bsk-[A-Za-z0-9]{48}\b"),
        "P0",
        "OpenAI API key exposed; move server-side and revoke.",
    ),
    "aws-access-key": (
        re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"),
        "P0",
        "AWS key ID found; move to IAM roles/server secrets and deactivate.",
    ),
    "github-token": (
        re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}\b|\bgithub_pat_[A-Za-z0-9_]{50,}\b"),
        "P0",
        "GitHub personal token pattern found; remove and revoke immediately.",
    ),
    "slack-token": (
        re.compile(r"\bxox[abposr]-[A-Za-z0-9-]{20,}\b"),
        "P0",
        "Slack token found; move server-side and revoke.",
    ),
    "sendgrid-key": (
        re.compile(r"\bSG\.[A-Za-z0-9_-]{22}\.[A-Za-z0-9_-]{43}\b"),
        "P0",
        "SendGrid API key found; move server-side and revoke.",
    ),
    "supabase-secret-key": (
        re.compile(r"\bsb_secret_[A-Za-z0-9_-]{20,}\b"),
        "P0",
        "Supabase secret key found; never ship in frontend and rotate immediately.",
    ),
    "private-key-pem": (
        re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----"),
        "P0",
        "Private key material detected; remove and replace immediately.",
    ),
}


@dataclass
class Finding:
    domain: int
    severity: str
    status: str
    title: str
    evidence: str
    remediation: str


@dataclass
class ProbeReport:
    version: str = VERSION
    stack: dict[str, list[str]] = field(default_factory=dict)
    findings: list[Finding] = field(default_factory=list)
    metrics: dict[str, Any] = field(default_factory=dict)
    blocked: list[str] = field(default_factory=list)

    def add(self, domain: int, severity: str, status: str, title: str, evidence: str, remediation: str) -> None:
        self.findings.append(Finding(domain, severity, status, title, evidence, remediation))

    def has_launch_blockers(self) -> bool:
        return any(f.status == "FAIL" and f.severity in {"P0", "P1"} for f in self.findings)


class PageParser(HTMLParser):
    """Lightweight HTML metadata, image, link, and JSON-LD extractor."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.html_lang: str | None = None
        self.charset: str | None = None
        self.viewport: str | None = None
        self.title: str = ""
        self._in_title = False
        self._in_jsonld = False
        self._jsonld_buf: list[str] = []
        self.jsonld_blocks: list[str] = []
        self.meta: dict[str, str] = {}
        self.canonical: str | None = None
        self.icons: list[dict[str, str]] = []
        self.images: list[dict[str, str]] = []
        self.links: list[str] = []
        self.mixed_http_assets: list[str] = []
        self.forms: list[dict[str, Any]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr = {k.lower(): (v or "") for k, v in attrs}
        t = tag.lower()
        if t == "html":
            self.html_lang = attr.get("lang") or None
        elif t == "title":
            self._in_title = True
        elif t == "meta":
            if "charset" in attr:
                self.charset = attr["charset"]
            name = (attr.get("name") or attr.get("property") or "").lower()
            content = attr.get("content", "")
            if name:
                self.meta[name] = content
            if name == "viewport":
                self.viewport = content
        elif t == "link":
            rel = {r.lower() for r in attr.get("rel", "").split()}
            href = attr.get("href", "")
            if "canonical" in rel and href:
                self.canonical = href
            if rel & {"icon", "shortcut", "apple-touch-icon", "manifest"}:
                self.icons.append({"rel": " ".join(sorted(rel)), "href": href, "sizes": attr.get("sizes", "")})
            if href.startswith("http://"):
                self.mixed_http_assets.append(href)
        elif t == "img":
            src = attr.get("src", "")
            self.images.append({
                "src": src,
                "has_alt": "alt" in attr,
                "alt": attr.get("alt", ""),
                "width": attr.get("width", ""),
                "height": attr.get("height", ""),
                "loading": attr.get("loading", ""),
            })
            if src.startswith("http://"):
                self.mixed_http_assets.append(src)
        elif t == "script":
            src = attr.get("src", "")
            if src.startswith("http://"):
                self.mixed_http_assets.append(src)
            if attr.get("type", "").lower() == "application/ld+json":
                self._in_jsonld = True
                self._jsonld_buf = []
        elif t == "a":
            href = attr.get("href", "").strip()
            if href:
                self.links.append(href)
        elif t == "form":
            self.forms.append({"action": attr.get("action", ""), "method": attr.get("method", "get").lower()})

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t == "title":
            self._in_title = False
        elif t == "script" and self._in_jsonld:
            self._in_jsonld = False
            self.jsonld_blocks.append("".join(self._jsonld_buf).strip())

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self.title += data
        if self._in_jsonld:
            self._jsonld_buf.append(data)


def _resolve_validated(hostname: str, scheme: str, allow_local: bool = False) -> str:
    """Resolve once and return the first IP, refusing any non-public answer.

    Raises ValueError with a user-facing message. Callers connect to the
    returned IP (with the original hostname kept for Host/SNI) so a DNS
    rebinding answer can never swap the destination between validation
    and connection.
    """
    port = 443 if scheme == "https" else 80
    try:
        infos = socket.getaddrinfo(hostname, port)
    except OSError as exc:
        raise ValueError(f"DNS resolution failed for {hostname}: {exc}") from exc
    first_ip = infos[0][4][0].split("%")[0]
    if allow_local:
        return first_ip
    for info in infos:
        ip_str = info[4][0].split("%")[0]
        ip_obj = ipaddress.ip_address(ip_str)
        if (
            ip_obj.is_private
            or ip_obj.is_loopback
            or ip_obj.is_link_local
            or ip_obj.is_multicast
            or ip_obj.is_reserved
            or ip_obj.is_unspecified
        ):
            raise ValueError(
                f"Refusing non-public resolved IP address ({ip_str}); pass --allow-local for local dev servers."
            )
    return first_ip


def validate_public_url(raw_url: str, allow_local: bool = False) -> tuple[bool, str]:
    """Validate HTTP(S) URL and block private/loopback/link-local SSRF destinations."""
    parsed = urlparse.urlparse(raw_url)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        return False, "Only http(s) URLs with a valid hostname are permitted."
    if parsed.username or parsed.password:
        return False, "URLs containing embedded credentials are rejected."
    if allow_local:
        return True, ""
    try:
        _resolve_validated(parsed.hostname, parsed.scheme)
    except ValueError as exc:
        return False, str(exc)
    return True, ""


class _PinnedHTTPConnection(http.client.HTTPConnection):
    """HTTP connection that dials a pre-validated IP instead of re-resolving."""

    pinned_ip = ""

    def connect(self) -> None:
        self.sock = socket.create_connection(
            (self.pinned_ip, self.port), timeout=self.timeout, source_address=self.source_address
        )


class _PinnedHTTPSConnection(http.client.HTTPSConnection):
    """HTTPS connection pinned to a validated IP; SNI/Host keep the real hostname."""

    pinned_ip = ""

    def connect(self) -> None:
        self.sock = socket.create_connection(
            (self.pinned_ip, self.port), timeout=self.timeout, source_address=self.source_address
        )
        self.sock = self._context.wrap_socket(self.sock, server_hostname=self.host)


def _pinned_handler_classes(pins: dict[str, str], allow_local: bool) -> tuple[type, type]:
    """Build HTTP(S) handler classes whose connections dial pins[host] (resolving+validating on miss)."""

    def pinned_class(base, is_https):
        def connect(self):
            host_only = self.host.rsplit(":", 1)[0].strip("[]")
            ip = pins.get(host_only)
            if ip is None:
                ip = _resolve_validated(host_only, "https" if is_https else "http", allow_local=allow_local)
                pins[host_only] = ip
            self.pinned_ip = ip
            if is_https:
                _PinnedHTTPSConnection.connect(self)
            else:
                _PinnedHTTPConnection.connect(self)

        return type(f"_Pinned{'HTTPS' if is_https else 'HTTP'}Conn", (base,), {"connect": connect})

    class _HTTPHandler(urlrequest.HTTPHandler):
        def http_open(self, req):
            return self.do_open(pinned_class(http.client.HTTPConnection, False), req)

    class _HTTPSHandler(urlrequest.HTTPSHandler):
        def https_open(self, req):
            return self.do_open(
                pinned_class(http.client.HTTPSConnection, True),
                req,
                context=self._context,
            )

    return _HTTPHandler, _HTTPSHandler


class SafeRedirectHandler(urlrequest.HTTPRedirectHandler):
    """Allow redirects only within the audited host/www-variant and safe public IPs."""

    def __init__(self, allowed_hosts: set[str], allow_local: bool) -> None:
        self.allowed_hosts = allowed_hosts
        self.allow_local = allow_local

    def redirect_request(self, req: Any, fp: Any, code: int, msg: str, headers: Any, newurl: str) -> Any:
        target = urlparse.urljoin(req.full_url, newurl)
        parsed = urlparse.urlparse(target)
        if parsed.hostname not in self.allowed_hosts:
            return None
        ok, _ = validate_public_url(target, allow_local=self.allow_local)
        if not ok:
            return None
        return super().redirect_request(req, fp, code, msg, headers, target)


def fetch_url(url: str, allowed_hosts: set[str], allow_local: bool = False, method: str = "GET") -> dict[str, Any]:
    """Perform a bounded, SSRF-guarded HTTP request."""
    ok, err = validate_public_url(url, allow_local=allow_local)
    if not ok:
        return {"error": err}
    pins: dict[str, str] = {}
    http_handler_cls, https_handler_cls = _pinned_handler_classes(pins, allow_local)
    opener = urlrequest.build_opener(
        http_handler_cls(),
        https_handler_cls(),
        SafeRedirectHandler(allowed_hosts, allow_local),
    )
    req = urlrequest.Request(url, method=method, headers={"User-Agent": USER_AGENT})
    try:
        with opener.open(req, timeout=REQUEST_TIMEOUT) as resp:
            body = b"" if method == "HEAD" else resp.read(MAX_HTML_BYTES + 1)
            truncated = len(body) > MAX_HTML_BYTES
            headers = {k.lower(): v for k, v in resp.headers.items()}
            return {
                "status": resp.status,
                "url": resp.geturl(),
                "headers": headers,
                "body": body[:MAX_HTML_BYTES].decode("utf-8", errors="replace"),
                "truncated": truncated,
            }
    except urlerror.HTTPError as exc:
        return {
            "status": exc.code,
            "url": exc.geturl(),
            "headers": {k.lower(): v for k, v in (exc.headers.items() if exc.headers else [])},
            "body": exc.read(65536).decode("utf-8", errors="replace") if method != "HEAD" else "",
        }
    except Exception as exc:  # noqa: BLE001
        return {"error": str(exc)}


def scan_text_for_secrets(text: str, location: str, report: ProbeReport) -> None:
    """Scan text for high-confidence secret shapes without ever recording raw secret values."""
    for lineno, line in enumerate(text.splitlines(), start=1):
        for kind, (pattern, sev, advice) in SECRET_PATTERNS.items():
            if pattern.search(line):
                report.add(
                    domain=2,
                    severity=sev,
                    status="FAIL",
                    title=f"Exposed secret candidate ({kind})",
                    evidence=f"{location}:{lineno} matched `{kind}` ([REDACTED])",
                    remediation=advice,
                )


def detect_stack(repo: Path) -> dict[str, list[str]]:
    """Detect frameworks, hosting configs, and key services in a repository."""
    frameworks: list[str] = []
    hosting: list[str] = []
    pkg_json = repo / "package.json"
    if pkg_json.is_file():
        try:
            pkg = json.loads(pkg_json.read_text(encoding="utf-8", errors="replace"))
            deps = {**pkg.get("dependencies", {}), **pkg.get("devDependencies", {})}
            for name, label in [
                ("next", "Next.js"), ("astro", "Astro"), ("nuxt", "Nuxt"),
                ("@sveltejs/kit", "SvelteKit"), ("react", "React"), ("vue", "Vue"),
                ("vite", "Vite"), ("@supabase/supabase-js", "Supabase"), ("stripe", "Stripe"),
            ]:
                if name in deps:
                    frameworks.append(label)
        except json.JSONDecodeError:
            frameworks.append("Node.js (invalid package.json)")
    for marker, label in [
        ("vercel.json", "Vercel"), ("netlify.toml", "Netlify"),
        ("wrangler.toml", "Cloudflare"), ("Dockerfile", "Docker"),
        ("nginx.conf", "Nginx"),
    ]:
        if (repo / marker).exists():
            hosting.append(label)
    if (repo / "index.html").is_file() and not frameworks:
        frameworks.append("Static HTML")
    return {"frameworks": frameworks, "hosting": hosting}


def audit_html_content(html_text: str, source_label: str, report: ProbeReport) -> PageParser:
    """Audit HTML metadata, social tags, favicons, alt text, images, and JSON-LD."""
    parser = PageParser()
    parser.feed(html_text)
    title = parser.title.strip()
    desc = parser.meta.get("description", "").strip()

    if not parser.html_lang:
        report.add(12, "P1", "FAIL", "Missing <html lang> attribute", source_label, "Set `<html lang=\"en\">` (or active locale).")
    if not parser.viewport:
        report.add(13, "P1", "FAIL", "Missing viewport meta tag", source_label, "Add `<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">`.")
    elif "user-scalable=no" in parser.viewport.lower() or "maximum-scale=1" in parser.viewport.lower():
        report.add(12, "P1", "FAIL", "Pinch-zoom disabled in viewport meta", f"{source_label}: {parser.viewport}", "Remove `user-scalable=no` / `maximum-scale=1` for WCAG zoom support.")

    if not title:
        report.add(5, "P1", "FAIL", "Missing <title> tag", source_label, "Add a unique, descriptive `<title>` tag.")
    elif title.lower() in {"create next app", "vite app", "react app", "document"}:
        report.add(5, "P1", "FAIL", "Default template <title> left in HTML", f"{source_label}: `{title}`", "Replace default starter title with production page title.")

    if not desc:
        report.add(5, "P2", "FAIL", "Missing meta description", source_label, "Add a concise page-specific `<meta name=\"description\">`.")

    robots_meta = parser.meta.get("robots", "").lower()
    if "noindex" in robots_meta:
        report.add(21, "P0", "FAIL", "Production HTML contains noindex robots meta", f"{source_label}: `{robots_meta}`", "Remove `noindex` on public production pages.")

    og_image = parser.meta.get("og:image", "")
    if not parser.meta.get("og:title") or not og_image:
        report.add(6, "P2", "FAIL", "Incomplete Open Graph metadata", source_label, "Provide `og:title`, `og:description`, `og:url`, and absolute HTTPS `og:image` (1200x630).")
    elif not og_image.startswith("https://"):
        report.add(6, "P1", "FAIL", "og:image is not an absolute HTTPS URL", f"{source_label}: `{og_image}`", "Resolve `og:image` against production `https://` origin.")

    if not any("icon" in i["rel"] for i in parser.icons):
        report.add(7, "P2", "FAIL", "No <link rel='icon'> found in HTML", source_label, "Add square 48px-multiple or SVG favicon `<link rel='icon'>`.")

    missing_alt = [img["src"] or "<inline-img>" for img in parser.images if not img["has_alt"]]
    if missing_alt:
        report.add(9, "P1", "FAIL", f"{len(missing_alt)} <img> element(s) missing alt attribute", f"{source_label}: {', '.join(missing_alt[:5])}", "Add descriptive `alt` text or `alt=\"\"` for decorative images.")

    missing_dims = [img["src"] or "<inline-img>" for img in parser.images if not (img["width"] and img["height"])]
    if missing_dims:
        report.add(10, "P2", "FAIL", f"{len(missing_dims)} <img> element(s) missing explicit width/height", f"{source_label}: {', '.join(missing_dims[:5])}", "Specify `width` and `height` attributes to prevent CLS.")

    if parser.mixed_http_assets:
        report.add(3, "P1", "FAIL", "Insecure http:// asset references in HTML", f"{source_label}: {', '.join(parser.mixed_http_assets[:5])}", "Upgrade all subresource URLs to `https://` or relative paths.")

    for idx, block in enumerate(parser.jsonld_blocks, start=1):
        if "<" in block:
            report.add(21, "P1", "FAIL", "Unescaped `<` inside JSON-LD block", f"{source_label} jsonld#{idx}", "Escape `<` as `\\u003c` before serializing JSON-LD into HTML.")
        try:
            json.loads(block)
        except json.JSONDecodeError as exc:
            report.add(21, "P1", "FAIL", "Invalid JSON-LD syntax", f"{source_label} jsonld#{idx}: {exc}", "Fix JSON-LD serialization.")

    if "lorem ipsum" in html_text.lower():
        report.add(19, "P1", "FAIL", "Placeholder 'Lorem ipsum' text detected", source_label, "Replace placeholder copy before launch.")

    return parser


def audit_repo(repo_path: Path, report: ProbeReport) -> None:
    """Scan local repository files for secrets, env hygiene, and HTML issues."""
    if not repo_path.is_dir():
        report.add(20, "P0", "BLOCKED", "Repository path not found", str(repo_path), "Supply a valid repository directory.")
        return
    report.stack = detect_stack(repo_path)

    gitignore = repo_path / ".gitignore"
    if gitignore.is_file():
        gi_text = gitignore.read_text(encoding="utf-8", errors="replace")
        if ".env" not in gi_text:
            report.add(2, "P1", "FAIL", "`.gitignore` does not ignore `.env` files", str(gitignore), "Add `.env` and `.env.*` (except `.env.example`) to `.gitignore`.")
    else:
        report.add(2, "P2", "FAIL", "Missing `.gitignore` file", str(repo_path), "Add `.gitignore` excluding `.env*`, build artifacts, and secrets.")

    scanned = 0
    def _iter_repo_files(root: Path) -> list[Path]:
        out: list[Path] = []
        for cur, dirs, names in os.walk(root, followlinks=False):
            cur_path = Path(cur)
            dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and not (cur_path / d).is_symlink())
            for name in sorted(names):
                fp = cur_path / name
                if not fp.is_symlink() and fp.is_file():
                    out.append(fp)
        return out

    for path in _iter_repo_files(repo_path):
        if scanned >= MAX_REPO_FILES:
            report.blocked.append(f"Repo scan capped at {MAX_REPO_FILES} files.")
            break
        if path.name.startswith(".env") and path.name not in {".env.example", ".env.sample", ".env.template"}:
            report.add(2, "P0", "FAIL", "Environment file present in workspace", path.relative_to(repo_path).as_posix(), "Ensure `.env*` files are untracked, gitignored, and never bundled.")
            continue
        if path.suffix.lower() not in TEXT_EXTENSIONS:
            continue
        if path.stat().st_size > MAX_FILE_BYTES:
            continue
        scanned += 1
        content = path.read_text(encoding="utf-8", errors="replace")
        rel = path.relative_to(repo_path).as_posix()
        scan_text_for_secrets(content, rel, report)
        if path.suffix.lower() in {".html", ".htm"}:
            audit_html_content(content, rel, report)
    report.metrics["repo_files_scanned"] = scanned


def check_tls_certificate(hostname: str, port: int, report: ProbeReport) -> None:
    """Verify TLS handshake and certificate validity."""
    ctx = ssl.create_default_context()
    try:
        try:
            pinned_ip = _resolve_validated(hostname, "https")
        except ValueError as exc:
            report.add(3, "P0", "FAIL", "Refusing TLS probe to non-public host", f"{hostname}:{port} -> {exc}", "Probe only public production hosts.")
            return
        with socket.create_connection((pinned_ip, port), timeout=REQUEST_TIMEOUT) as sock:
            with ctx.wrap_socket(sock, server_hostname=hostname) as ssock:
                cert = ssock.getpeercert()
                report.metrics["tls_version"] = ssock.version()
                if cert and "notAfter" in cert:
                    report.metrics["tls_not_after"] = cert["notAfter"]
    except Exception as exc:  # noqa: BLE001
        report.add(3, "P0", "FAIL", "TLS handshake/certificate verification failed", f"{hostname}:{port} -> {exc}", "Install a valid TLS certificate matching the domain.")


def audit_url(url: str, report: ProbeReport, allow_local: bool = False, max_links: int = 15) -> None:
    """Run passive HTTP, header, TLS, robots.txt, sitemap, 404, and bounded link checks."""
    parsed = urlparse.urlparse(url)
    host = parsed.hostname or ""
    allowed_hosts = {host, host.removeprefix("www.") if host.startswith("www.") else f"www.{host}"}

    res = fetch_url(url, allowed_hosts, allow_local=allow_local)
    if "error" in res:
        report.add(20, "P0", "BLOCKED", "Unable to fetch target URL", f"{url}: {res['error']}", "Verify URL, DNS, network access, or preview availability.")
        return

    status = res["status"]
    headers = res["headers"]
    report.metrics["root_status"] = status
    report.metrics["final_url"] = res["url"]

    if status in {403, 429}:
        report.blocked.append(f"Target returned HTTP {status}; bot/rate protection may block automated checks.")
        return
    if status >= 400:
        report.add(20, "P0", "FAIL", f"Target returned HTTP {status}", res["url"], "Restore HTTP 200 on production entry URL.")
        return

    if parsed.scheme == "https" and not allow_local:
        check_tls_certificate(host, parsed.port or 443, report)

    for hdr, sev, title in [
        ("strict-transport-security", "P1", "Missing Strict-Transport-Security (HSTS) header"),
        ("content-security-policy", "P1", "Missing Content-Security-Policy (CSP) header"),
        ("x-content-type-options", "P1", "Missing X-Content-Type-Options: nosniff header"),
        ("referrer-policy", "P2", "Missing Referrer-Policy header"),
        ("permissions-policy", "P2", "Missing Permissions-Policy header"),
    ]:
        if hdr not in headers:
            report.add(3, sev, "FAIL", title, res["url"], f"Configure `{hdr}` in edge/host headers.")

    if "x-frame-options" not in headers and "frame-ancestors" not in headers.get("content-security-policy", "").lower():
        report.add(3, "P1", "FAIL", "Missing clickjacking defense (X-Frame-Options or CSP frame-ancestors)", res["url"], "Add `frame-ancestors 'none'` (or explicit origins) and `X-Frame-Options`.")

    if "noindex" in headers.get("x-robots-tag", "").lower():
        report.add(21, "P0", "FAIL", "Production response sends X-Robots-Tag: noindex", res["url"], "Remove `noindex` header on production pages.")

    scan_text_for_secrets(res["body"], res["url"], report)
    parser = audit_html_content(res["body"], res["url"], report)

    base = f"{parsed.scheme}://{parsed.netloc}"
    robots = fetch_url(f"{base}/robots.txt", allowed_hosts, allow_local=allow_local)
    if robots.get("status") == 200:
        rbody = robots["body"]
        if re.search(r"(?im)^Disallow:\s*/\s*$", rbody):
            report.add(8, "P0", "FAIL", "robots.txt blocks entire site (`Disallow: /`)", f"{base}/robots.txt", "Allow public crawlers in production `robots.txt`.")
        if "sitemap:" not in rbody.lower():
            report.add(8, "P2", "FAIL", "robots.txt omits Sitemap directive", f"{base}/robots.txt", f"Add `Sitemap: {base}/sitemap.xml` to `robots.txt`.")
    else:
        report.add(8, "P2", "FAIL", "Missing or unreachable /robots.txt", f"{base}/robots.txt -> {robots.get('status', robots.get('error'))}", "Serve a valid `/robots.txt` at domain root.")

    sitemap = fetch_url(f"{base}/sitemap.xml", allowed_hosts, allow_local=allow_local)
    if sitemap.get("status") == 200:
        sbody = sitemap["body"]
        if "<!DOCTYPE" in sbody.upper() or "<!ENTITY" in sbody.upper():
            report.add(8, "P1", "FAIL", "Unexpected DOCTYPE/ENTITY declaration in sitemap.xml", f"{base}/sitemap.xml", "Serve clean UTF-8 XML sitemap without DTD declarations.")
        else:
            try:
                root = ET.fromstring(sbody)
                locs = [el.text.strip() for el in root.iter() if el.tag.endswith("loc") and el.text]
                report.metrics["sitemap_urls"] = len(locs)
                if any("localhost" in u or "127.0.0.1" in u for u in locs):
                    report.add(8, "P1", "FAIL", "Sitemap contains localhost URLs", f"{base}/sitemap.xml", "Generate sitemap URLs using production origin.")
            except ET.ParseError as exc:
                report.add(8, "P1", "FAIL", "Invalid XML in /sitemap.xml", f"{base}/sitemap.xml: {exc}", "Fix XML sitemap syntax.")
    else:
        report.add(8, "P2", "FAIL", "Missing /sitemap.xml", f"{base}/sitemap.xml -> {sitemap.get('status', sitemap.get('error'))}", "Publish canonical `/sitemap.xml`.")

    not_found = fetch_url(f"{base}/__launch-readiness-404-probe__", allowed_hosts, allow_local=allow_local)
    if not_found.get("status") == 200:
        report.add(14, "P1", "FAIL", "Nonexistent route returns HTTP 200 (soft 404)", f"{base}/__launch-readiness-404-probe__", "Serve a custom 404 page with true HTTP 404 status.")

    checked = 0
    for href in parser.links:
        if checked >= max_links:
            break
        if href.startswith(("#", "mailto:", "tel:", "javascript:")):
            continue
        target = urlparse.urljoin(res["url"], href)
        tp = urlparse.urlparse(target)
        if tp.hostname not in allowed_hosts:
            continue
        checked += 1
        lres = fetch_url(target, allowed_hosts, allow_local=allow_local, method="HEAD")
        lst = lres.get("status")
        if lst and lst >= 404 and lst != 429:
            report.add(15, "P1", "FAIL", f"Broken internal link (HTTP {lst})", target, "Fix or remove broken route.")
    report.metrics["internal_links_checked"] = checked


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Passive website launch readiness preflight probe.")
    parser.add_argument("--repo", type=Path, help="Path to local repository or static build folder.")
    parser.add_argument("--url", help="Authorized target http(s):// URL.")
    parser.add_argument("--allow-local", action="store_true", help="Permit localhost/private IPs for local testing.")
    parser.add_argument("--max-links", type=int, default=15, help="Max same-host links to check (default: 15).")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON output.")
    args = parser.parse_args(argv)

    if not args.repo and not args.url:
        parser.error("Provide at least one of --repo or --url.")

    report = ProbeReport()
    if args.repo:
        audit_repo(args.repo, report)
    if args.url:
        audit_url(args.url, report, allow_local=args.allow_local, max_links=args.max_links)

    if args.json:
        print(json.dumps(asdict(report), indent=2))
    else:
        print(f"Website Launch Readiness Probe v{VERSION}")
        if report.stack:
            print(f"Detected stack: {report.stack}")
        print(f"Findings: {len(report.findings)} | Metrics: {report.metrics}")
        for f in report.findings:
            print(f"[{f.severity}] [Domain {f.domain}] {f.title} -- {f.evidence}")
        if report.blocked:
            print(f"Blocked/Warnings: {report.blocked}")

    if any(f.status == "BLOCKED" and f.severity == "P0" for f in report.findings):
        return 2
    return 1 if report.has_launch_blockers() else 0


if __name__ == "__main__":
    sys.exit(main())
