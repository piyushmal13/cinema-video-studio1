# Central multi-agent production house

## Architecture

One Executive Producer / Central Director owns the production contract and final decision. Twenty-eight specialist departments are represented in `scripts/agent_system.py`. The coordinator records real executions, durations, errors and explicit capability gaps in `out/agent_manifest.json`.

Software product briefs also run through two dedicated specialists before and after the storyboard: a **Senior Software Product Architect** reads the exact workflow labels, product name, example note and CTA from the brief, and a **Motion Graphic Designer** owns the colour field, workflow illustration and continuous camera motion of designed scenes.

This is a structured multi-agent workflow, not twenty parallel paid model calls. Existing deterministic Python functions and already-configured model providers remain the workers. The default execution uses local logic wherever possible; model calls are bounded and optional. The Research Librarian now syncs a bounded public RSS/Atom feed set into a cache-backed SQLite Creative Intelligence Library and labels all retrieved items as research leads until independently verified. Product campaigns also activate a same-host, robots-aware public-site auditor that captures visible feature evidence without inventing outcomes.

## Departments

1. Executive Producer
2. Global Trend Intelligence
3. Reference Video Analyst
4. Social Account Intelligence
5. Research Librarian
6. Subject Fact Checker
7. Product Intelligence
8. Audience Psychologist
9. Story Architect
10. Scriptwriter
11. Hook & Retention Engineer
12. Storyboard Director
13. Visual Art Director
14. Rights-aware Asset Researcher
13. Senior Software Product Architect
14. 2D / 3D & CGI Supervisor
15. Motion Graphic Designer
16. Voice & Sound Director
17. Senior Film Editor
18. Independent Film Critic
19. Publishing & Distribution
20. Performance Learning Analyst

## Capability honesty

Social platform post analysis, global trend discovery, product-site inspection, multimodal reference understanding, GPU generation and performance analytics are capability-gated. A department marked `not_configured` is not presented as having completed work. Platform restrictions, absent credentials, model availability and free-tier quotas are recorded as constraints rather than bypassed.

## Production modes

- `market_update`: evidence-first financial newsroom, source timestamps, explicit uncertainty, no invented live prices.
- `product_campaign`: product inspection and claim ledger before marketing.
- `education_series`: lesson sequence and continuity metadata.
- `original_film`: creative-led film with research only when requested or required.

## Execution contract

Every executed department records status, start/finish time, duration and a bounded output summary. Failures remain visible and are re-raised; they cannot silently become successful completions. The manifest contains no prompt secrets, API keys, full narration or raw provider payloads.

The department registry is a control-plane contract. It does not imply that every optional external capability is already connected. End-to-end Telegram delivery and real platform analytics still require external service configuration and a real production test.
