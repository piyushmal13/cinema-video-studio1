"""Dispatch four independent reference-led genre benchmark films through GitHub Actions."""
from __future__ import annotations

import argparse
import json
import os
import time
import urllib.error
import urllib.request


SUITE_PROMPTS = (
    {
        "genre": "product_commercial",
        "prompt": (
            "Create an original 30-second vertical product commercial for a fictional integrated "
            "brokerage operations platform. Audience: brokerage owners and operations teams. "
            "Narrative: the pain of disconnected systems; fragmented trading-terminal, client-management "
            "and back-office interface panels; progressive reveal of one connected workflow; a six-tile "
            "feature constellation (trading terminal, CRM, liquidity, back office, plugins, reporting); "
            "handle the objection 'Already have an ecosystem?'; reassure that integration can work with "
            "existing tools; finish with a clean 'Book a demo' CTA. Build polished fictional interface "
            "visuals, but never imply they are a real product or invent capabilities beyond this brief. "
            "Use purposeful cursor/focus choreography, layered panels, kinetic phrase reveals and precise "
            "sound accents. No stick figures, mascots, generic cartoon people, static title-card sequence, "
            "random transitions or fake testimonials."
        ),
    },
    {
        "genre": "market_explainer",
        "prompt": (
            "Create an original 35-second vertical market explainer: how changes in US real yields can "
            "influence gold. Research and verify any current market figures before showing them; if live "
            "figures cannot be verified, explain the mechanism without numbers. Story: sharp hook, verified "
            "evidence, causal mechanism, market implication, uncertainty/risk and concise takeaway. Use "
            "real relevant market footage, source-labelled charts only when data is verified, kinetic "
            "annotations and fast but readable graphic reveals. Never invent prices, returns, dates or "
            "forecasts. No stick figures, random transitions or generic finance stock imagery."
        ),
    },
    {
        "genre": "human_documentary",
        "prompt": (
            "Create an original 35-second vertical human documentary short about the quiet pre-market "
            "ritual of an independent trader. Treat the subject with empathy and specificity. Use "
            "observational, relevant footage, close details, natural light, room tone and human pauses. "
            "Narrative: human moment, context, observed detail, turning point, earned resolution. Do not "
            "invent a real person's identity, quote or biography; do not stage fake interview quotations. "
            "Use restrained kinetic typography and purposeful transitions, not constant impacts. No "
            "stick-figure animation, mascots, generic cartoon people or stock-footage montage without "
            "narrative relevance."
        ),
    },
    {
        "genre": "educational_explainer",
        "prompt": (
            "Create an original 30-second vertical educational explainer showing how a trade moves from "
            "order placement through broker-side processing to execution and account update. Explain the "
            "generic concepts accurately; do not claim every broker uses the same architecture. Use a "
            "clear animated process diagram, layered interface panels, focused callouts, progressive "
            "typography and a visual demonstration that changes with each spoken idea. Keep labels concise "
            "and readable. No invented latency figures, performance claims, fake UI branding, stick figures, "
            "mascots, random transitions or static slide-deck pacing."
        ),
    },
)


def dispatch_suite(repo: str, workflow: str, token: str, output_format: str = "vertical",
                   pause_seconds: float = 12.0) -> list[dict[str, str]]:
    """Dispatch independent productions; fail loudly if GitHub rejects any request."""
    if not token.strip():
        raise ValueError("GITHUB_TOKEN is required to dispatch the production suite.")
    if output_format not in {"vertical", "landscape"}:
        raise ValueError("format must be vertical or landscape")
    endpoint = f"https://api.github.com/repos/{repo}/actions/workflows/{workflow}/dispatches"
    results: list[dict[str, str]] = []
    for index, item in enumerate(SUITE_PROMPTS):
        payload = json.dumps({
            "ref": "main",
            "inputs": {"prompt": item["prompt"], "format": output_format},
        }).encode("utf-8")
        request = urllib.request.Request(
            endpoint,
            data=payload,
            headers={
                "Authorization": f"Bearer {token}",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
                "Content-Type": "application/json",
                "User-Agent": "cinema-reference-director-suite/1.0",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                if response.status not in {200, 201, 204}:
                    raise RuntimeError(f"GitHub rejected {item['genre']} with HTTP {response.status}")
        except urllib.error.HTTPError as error:
            detail = error.read().decode("utf-8", errors="replace")[:800]
            raise RuntimeError(
                f"GitHub rejected {item['genre']} with HTTP {error.code}: {detail}"
            ) from error
        results.append({"genre": item["genre"], "status": "dispatched"})
        print(f"Dispatched {item['genre']} ({index + 1}/{len(SUITE_PROMPTS)})")
        if index < len(SUITE_PROMPTS) - 1 and pause_seconds > 0:
            time.sleep(pause_seconds)
    return results


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY", "piyushmal13/cinema-video-studio1"))
    parser.add_argument("--workflow", default="render-video.yml")
    parser.add_argument("--format", choices=("vertical", "landscape"), default="vertical")
    parser.add_argument("--pause-seconds", type=float, default=12.0)
    args = parser.parse_args()
    result = dispatch_suite(
        args.repo, args.workflow, os.environ.get("GITHUB_TOKEN", ""),
        args.format, args.pause_seconds,
    )
    print(json.dumps({"dispatched": result, "count": len(result)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
