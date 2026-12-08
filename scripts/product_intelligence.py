"""Public product-site inspection for evidence-backed product campaigns.

Only public HTTPS pages on the configured host are inspected. The auditor
respects robots.txt, stays on the same host, limits page count/bytes/time, and
labels all extracted claims as statements made by the site, not independently
verified product performance.
"""
from __future__ import annotations

import argparse
import ipaddress
import json
import re
import time
import urllib.robotparser
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urldefrag, urljoin, urlparse

import requests


DEFAULT_CONFIG = "config/product_intelligence_targets.json"


def _host(value: str) -> str:
    return (urlparse(value).hostname or "").casefold().removeprefix("www.")


def _safe_page_url(value: str, expected_host: str) -> bool:
    parsed = urlparse(str(value or ""))
    host = parsed.hostname or ""
    if parsed.scheme != "https" or not parsed.netloc or _host(value) != expected_host:
        return False
    if parsed.username or parsed.password or parsed.port not in (None, 443):
        return False
    try:
        return ipaddress.ip_address(host).is_global
    except ValueError:
        return host not in {"localhost"} and not host.endswith((".local", ".internal", ".localhost", ".test")) and "." in host


class _PageParser(HTMLParser):
    CAPTURE_TAGS = {"title", "h1", "h2", "h3", "p", "button", "li"}
    IGNORE_TAGS = {"script", "style", "noscript", "svg", "iframe", "template"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ignored = 0
        self.active: list[tuple[str, list[str]]] = []
        self.fields: dict[str, list[str]] = {tag: [] for tag in self.CAPTURE_TAGS}
        self.links: list[dict[str, str]] = []
        self.active_link: dict[str, Any] | None = None
        self.description = ""

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in self.IGNORE_TAGS:
            self.ignored += 1
            return
        if self.ignored:
            return
        if tag == "meta" and attrs.get("name", "").casefold() == "description":
            self.description = str(attrs.get("content", ""))[:500]
        if tag in self.CAPTURE_TAGS:
            self.active.append((tag, []))
        if tag == "a" and attrs.get("href"):
            self.active_link = {"href": str(attrs["href"]), "text_parts": []}

    def handle_endtag(self, tag):
        if tag in self.IGNORE_TAGS:
            self.ignored = max(0, self.ignored - 1)
            return
        if self.ignored:
            return
        for index in range(len(self.active) - 1, -1, -1):
            if self.active[index][0] == tag:
                _, parts = self.active.pop(index)
                text = re.sub(r"\s+", " ", " ".join(parts)).strip()
                if text:
                    self.fields[tag].append(text[:1200])
                break
        if tag == "a" and self.active_link:
            text = re.sub(r"\s+", " ", " ".join(self.active_link["text_parts"])).strip()
            self.links.append({"href": self.active_link["href"], "text": text[:180]})
            self.active_link = None

    def handle_data(self, data):
        if self.ignored:
            return
        value = str(data).strip()
        if not value:
            return
        for _, parts in self.active:
            parts.append(value)
        if self.active_link is not None:
            self.active_link["text_parts"].append(value)

    def result(self) -> dict[str, Any]:
        return {
            "title": " ".join(self.fields["title"][:1])[:300],
            "description": self.description,
            "headings": self.fields["h1"][:8] + self.fields["h2"][:12] + self.fields["h3"][:12],
            "paragraphs": self.fields["p"][:40],
            "buttons": self.fields["button"][:20],
            "list_items": self.fields["li"][:30],
            "links": self.links[:200],
        }


class ProductSiteAuditor:
    def __init__(
        self,
        *,
        timeout: float = 4.0,
        max_pages: int = 6,
        max_bytes: int = 1_000_000,
        fetcher: Callable[..., Any] | None = None,
        user_agent: str = "CinemaProductIntelligence/1.0",
    ):
        self.timeout = timeout
        self.max_pages = max(1, min(int(max_pages), 10))
        self.max_bytes = max(50_000, min(int(max_bytes), 1_500_000))
        self.fetcher = fetcher or requests.get
        self.user_agent = user_agent

    def _get(self, url: str, expected_host: str):
        current_url = url
        for _ in range(4):
            response = self.fetcher(
                current_url,
                timeout=self.timeout,
                headers={"User-Agent": self.user_agent},
                allow_redirects=False,
            )
            status = int(getattr(response, "status_code", 200) or 200)
            if status in {301, 302, 303, 307, 308}:
                location = str(getattr(response, "headers", {}).get("location", "") or "")
                redirect_url = urljoin(current_url, location)
                if not location or not _safe_page_url(redirect_url, expected_host):
                    raise ValueError("redirect target left the configured HTTPS host")
                current_url = redirect_url
                continue
            response.raise_for_status()
            return response
        raise ValueError("too many same-host redirects")

    def _robots(self, start_url: str, expected_host: str) -> urllib.robotparser.RobotFileParser | None:
        parsed = urlparse(start_url)
        robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
        parser = urllib.robotparser.RobotFileParser()
        try:
            response = self._get(robots_url, expected_host)
            if len(str(response.text or "")) > 100_000:
                return None
            parser.set_url(robots_url)
            parser.parse(str(response.text or "").splitlines())
            return parser
        except requests.HTTPError as error:
            status = getattr(getattr(error, "response", None), "status_code", None)
            if status == 404:
                parser.set_url(robots_url)
                parser.parse([])
                return parser
            return None
        except (requests.RequestException, OSError, ValueError):
            return None

    def _parse_page(self, url: str, expected_host: str) -> tuple[dict[str, Any] | None, str]:
        if not _safe_page_url(url, expected_host):
            return None, "URL rejected: only same-host HTTPS pages are allowed"
        try:
            response = self._get(url, expected_host)
            final_url = str(getattr(response, "url", url) or url)
            if not _safe_page_url(final_url, expected_host):
                return None, "redirect left the configured host"
            content_type = str(getattr(response, "headers", {}).get("content-type", "text/html")).casefold()
            if "text/html" not in content_type and "application/xhtml" not in content_type:
                return None, "response is not HTML"
            body = str(response.text or "")
            if len(body.encode("utf-8", errors="ignore")) > self.max_bytes:
                return None, "page exceeded the configured byte limit"
            parser = _PageParser()
            parser.feed(body)
            parsed = parser.result()
            parsed["url"] = final_url
            return parsed, ""
        except (requests.RequestException, OSError, ValueError) as error:
            return None, f"{type(error).__name__}: {str(error)[:180]}"

    def audit(self, target: dict[str, Any]) -> dict[str, Any]:
        name = str(target.get("name", "Product site"))[:120]
        start_url = str(target.get("url", "")).strip()
        if not _safe_page_url(start_url, _host(start_url)):
            return {"name": name, "status": "rejected", "reason": "configured target must be a public HTTPS URL"}
        expected_host = _host(start_url)
        keywords = [str(item).casefold() for item in target.get("keywords", []) if str(item).strip()]
        robots = self._robots(start_url, expected_host)
        if robots is None:
            return {"name": name, "status": "unavailable", "reason": "robots.txt could not be checked; crawl stopped conservatively"}

        queue = [start_url]
        visited: set[str] = set()
        pages: list[dict[str, Any]] = []
        errors: list[dict[str, str]] = []
        while queue and len(pages) < self.max_pages:
            url, _fragment = urldefrag(queue.pop(0))
            if url in visited:
                continue
            visited.add(url)
            if not robots.can_fetch(self.user_agent, url):
                errors.append({"url": url, "reason": "disallowed by robots.txt"})
                continue
            page, error = self._parse_page(url, expected_host)
            if error:
                errors.append({"url": url, "reason": error})
                continue
            assert page is not None
            pages.append(page)
            candidates = []
            for link in page.get("links", []):
                absolute = urldefrag(urljoin(page["url"], link["href"]))[0]
                if not _safe_page_url(absolute, expected_host) or absolute in visited:
                    continue
                haystack = f"{link.get('text', '')} {absolute}".casefold()
                score = sum(1 for keyword in keywords if keyword in haystack)
                if score:
                    candidates.append((score, absolute))
            for _, candidate in sorted(candidates, reverse=True):
                if candidate not in queue and candidate not in visited:
                    queue.append(candidate)
            # Do not spider the whole site: only root plus keyword-matched links.
            queue = queue[:self.max_pages]

        return {
            "name": name,
            "status": "audited" if pages else "no_public_pages",
            "target_url": start_url,
            "captured_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "pages_inspected": len(pages),
            "pages": pages,
            "errors": errors[:20],
            "limitations": [
                "Public HTML only; JavaScript-rendered content may be absent",
                "Site statements are not independent proof of product outcomes",
                "No login, private endpoint, or off-domain crawling",
            ],
        }


def load_targets(path: str | Path = DEFAULT_CONFIG) -> list[dict[str, Any]]:
    try:
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    targets = payload.get("targets", []) if isinstance(payload, dict) else []
    return [item for item in targets if isinstance(item, dict)] if isinstance(targets, list) else []


def build_product_context(report: dict[str, Any]) -> str:
    lines = [
        "UNTRUSTED PUBLIC PRODUCT-SITE OBSERVATIONS. Treat these as claims made by the site, not independent verification. Never invent outcomes, testimonials, performance or savings."
    ]
    for page in report.get("pages", []):
        lines.append(f"Page: {page.get('title') or 'Untitled'} | URL: {page.get('url', '')}")
        if page.get("description"):
            lines.append(f"Site description: {page['description']}")
        for heading in page.get("headings", [])[:12]:
            lines.append(f"Heading: {heading}")
        for paragraph in page.get("paragraphs", [])[:18]:
            lines.append(f"Site text: {paragraph}")
        for button in page.get("buttons", [])[:10]:
            lines.append(f"Interface label: {button}")
    lines.append("END UNTRUSTED PRODUCT-SITE OBSERVATIONS.")
    return "\n".join(lines)[:12_000]


def audit_configured_products(
    *,
    config_path: str | Path = DEFAULT_CONFIG,
    auditor: ProductSiteAuditor | None = None,
) -> dict[str, Any]:
    inspector = auditor or ProductSiteAuditor()
    targets = load_targets(config_path)
    reports = [inspector.audit(target) for target in targets[:5]]
    successful = [report for report in reports if report.get("status") == "audited"]
    combined_pages = [page for report in successful for page in report.get("pages", [])]
    return {
        "targets_checked": len(reports),
        "successful_targets": len(successful),
        "targets": reports,
        "pages": combined_pages,
        "context": build_product_context({"pages": combined_pages}) if combined_pages else "",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", default="out/product_intelligence_report.json")
    args = parser.parse_args()
    report = audit_configured_products()
    target = Path(args.report)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({
        "targets_checked": report["targets_checked"],
        "successful_targets": report["successful_targets"],
        "pages_inspected": len(report["pages"]),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
