"""Structured multi-department production brain.

The system is intentionally a coordinated workflow, not an uncontrolled swarm.
Departments return auditable status records; existing deterministic and model-
backed specialists remain the workers. Optional departments are explicitly
marked pending/skipped until their data source or capability is connected.
"""
from __future__ import annotations

import json
import os
import re
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Callable


@dataclass(frozen=True)
class Department:
    key: str
    name: str
    responsibility: str
    dependencies: tuple[str, ...] = ()
    capability: str = "local"
    optional: bool = False


DEPARTMENTS: tuple[Department, ...] = (
    Department("executive_producer", "Executive Producer", "Interpret the brief, constraints, format and production contract."),
    Department("trend_intelligence", "Global Trend Intelligence", "Discover current high-performing formats and explain their observable mechanics.", ("executive_producer",), "external_research", True),
    Department("reference_analyst", "Reference Video Analyst", "Inspect supplied or accessible reference media without copying protected expression.", ("executive_producer",), "multimodal_reference", True),
    Department("social_intelligence", "Social Account Intelligence", "Analyze accessible creator posts and capture dated, verifiable metrics.", ("trend_intelligence",), "platform_access", True),
    Department("research_librarian", "Research Librarian", "Gather source-linked facts, timestamps and provenance.", ("executive_producer",), "network_research", True),
    Department("subject_fact_checker", "Subject Fact Checker", "Preflight claims against available source context and flag unsupported specifics.", ("executive_producer",), "evidence_review"),
    Department("product_intelligence", "Product Intelligence", "Inspect actual product pages, workflows and evidence-backed features.", ("executive_producer",), "web_product_audit", True),
    Department("audience_psychologist", "Audience Psychologist", "Define audience, attention trigger, emotional arc and retention promise.", ("executive_producer",)),
    Department("story_architect", "Story Architect", "Choose the story structure and narrative progression.", ("executive_producer",)),
    Department("scriptwriter", "Scriptwriter", "Write original narration or preserve a user-supplied script exactly.", ("story_architect", "subject_fact_checker")),
    Department("hook_engineer", "Hook & Retention Engineer", "Design opening, resets, payoff and loop without misleading clickbait.", ("scriptwriter",)),
    Department("storyboard_director", "Storyboard Director", "Convert narration into purposeful, timed, filmable shots.", ("scriptwriter",)),
    Department("visual_art_director", "Visual Art Director", "Set adaptable visual grammar, palette, typography and camera language.", ("storyboard_director",)),
    Department("software_product_architect", "Senior Software Product Architect", "Extract the exact product workflow, CTA and constraints from a software promo brief.", ("executive_producer",)),
    Department("motion_graphic_designer", "Motion Graphic Designer", "Direct the colour system, workflow illustration and continuous motion of designed scenes.", ("visual_art_director",), "local"),
    Department("format_playbook_architect", "Content Format Playbook Architect", "Select the format brainstorm tree (news, explainer, ad, tutorial, market, story, travel, tech) and its story beats.", ("executive_producer",)),
    Department("news_highlight_editor", "News Highlight Editor", "Apply breaking-news hook, verification and ticker rules for news highlight reels.", ("format_playbook_architect",)),
    Department("explainer_curriculum_designer", "Explainer Curriculum Designer", "Build a step-by-step question, mechanism and proof sequence for explainer videos.", ("format_playbook_architect",)),
    Department("advertising_strategist", "Advertising & Offer Strategist", "Map pain, product proof, objection handling and one CTA for advertisement films.", ("format_playbook_architect",)),
    Department("tutorial_series_designer", "Tutorial Series Designer", "Structure day-wise episodes, steps, common mistakes and next-episode hooks.", ("format_playbook_architect",)),
    Department("vfx_supervisor", "VFX & Motion FX Supervisor", "Assign playbook VFX cues, camera cycles, transitions, sound accents and visual energy per scene.", ("visual_art_director",)),
    Department("keyframe_choreographer", "Keyframe Choreographer", "Author beat-synced keyframes, pattern interrupts and loop rhyme for every scene.", ("storyboard_director",)),
    Department("master_approval_editor", "Master Editor-in-Chief", "Score and repair the final storyboard, playbook coverage and edit plan before render.", ("scriptwriter", "storyboard_director", "visual_art_director", "vfx_supervisor")),
    Department("research_methodologist", "Research Methodologist", "Turn the brief and playbook into an auditable query plan, evidence questions and source policy.", ("executive_producer",), "local"),
    Department("deep_research_analyst", "Deep Research Analyst", "Run the bounded multi-source research sweep and keep source links, types and retrieval notes.", ("research_methodologist",), "network_research", True),
    Department("research_synthesizer", "Research Insight Synthesizer", "Convert retrieved notes into key findings, mechanism, risk notes, visual motifs, hook angles and accuracy rules.", ("deep_research_analyst",), "local"),
    Department("apple_product_film_director", "Clean Product Film Director", "Propose an Apple-keynote-style product cut with macro beauty, soft shadow and precise cursor choreography.", ("master_approval_editor",)),
    Department("cinematic_vfx_director", "Cinematic VFX Trailer Director", "Propose a high-impact trailer cut with volumetric light, speed ramps and dramatic shadow.", ("master_approval_editor",)),
    Department("kinetic_editorial_director", "Kinetic Editorial Director", "Propose a fast-retention editorial cut with kinetic type, split screens and beat-synced pulses.", ("master_approval_editor",)),
    Department("film_color_director", "Film Colour & Shadow Director", "Propose a filmic colour cut with warm skin tones, halation, shaped shadow and soft grain.", ("master_approval_editor",)),
    Department("final_cut_producer", "Final Cut Producer", "Score four finishing proposals, pick the winning cut and merge specialist scenes into one final production plan.", ("apple_product_film_director", "cinematic_vfx_director", "kinetic_editorial_director", "film_color_director")),
    Department("asset_researcher", "Rights-aware Asset Researcher", "Find relevant assets and preserve source, licence and attribution metadata.", ("storyboard_director",), "asset_providers", True),
    Department("cgi_supervisor", "2D / 3D & CGI Supervisor", "Route motion graphics and generated shots to compatible compute.", ("visual_art_director",), "gpu_worker", True),
    Department("audio_director", "Voice & Sound Director", "Direct voice, timing, score, sound effects and loudness.", ("scriptwriter",)),
    Department("editor", "Senior Film Editor", "Assemble pace, continuity, transitions, captions and finishing.", ("visual_art_director", "audio_director")),
    Department("film_critic", "Independent Film Critic", "Review pre-render visual coverage, repetition and known technical risks.", ("visual_art_director", "audio_director")),
    Department("frame_pixel_inspector", "Frame Pixel Inspector", "Measure every rendered frame for black, clipped and flat images.", ("editor",)),
    Department("motion_continuity_supervisor", "Motion Continuity Supervisor", "Confirm every scene moves and no shot freezes on the delivered file.", ("frame_pixel_inspector",)),
    Department("colour_exposure_supervisor", "Colour & Exposure Supervisor", "Check per-scene luma and visible detail on the rendered frames.", ("frame_pixel_inspector",)),
    Department("typography_guardian", "Typography & Safe-Zone Guardian", "Check headline fit, bullet counts and measured text collisions.", ("editor",)),
    Department("loudness_engineer", "Voice & Loudness Engineer", "Measure the delivered audio stream for presence, level and clipping.", ("audio_director",)),
    Department("publisher", "Publishing & Distribution", "Prepare platform-specific cover, captions, metadata and delivery.", ("film_critic",)),
    Department("delivery_operator", "Delivery Operator", "Verify the delivered file, caption, cover and receipt match the package.", ("publisher",)),
    Department("performance_analyst", "Performance Learning Analyst", "Learn from authorized retention, shares, saves and conversion analytics.", ("publisher",), "platform_analytics", True),
)

# Post-render inspection team. Each key matches a specialist in
# scripts/qc_team.py, so the manifest and the QC report use the same names.
QC_DEPARTMENTS: tuple[str, ...] = (
    "frame_pixel_inspector",
    "motion_continuity_supervisor",
    "colour_exposure_supervisor",
    "typography_guardian",
    "loudness_engineer",
    "delivery_operator",
)

DEPARTMENT_BY_KEY = {department.key: department for department in DEPARTMENTS}

_MARKET = re.compile(r"\b(market update|today'?s market|forex|xauusd|gold price|nifty|nasdaq|trading news|economic calendar)\b", re.I)
_PRODUCT = re.compile(r"\b(product|tradebook|feature|website|landing page|campaign|advertisement|ad film)\b", re.I)
_EDUCATION = re.compile(r"\b(day\s*\d+|day\s+one|lesson|academy|tutorial|teach|beginner|course|explainer|step by step)\b", re.I)
_NEWS = re.compile(r"\b(breaking news|news highlight|news flash|headline news|current affairs)\b", re.I)


def detect_production_mode(prompt: str, topic_kind: str = "") -> str:
    text = str(prompt or "")
    if topic_kind == "market_update" or _MARKET.search(text):
        return "market_update"
    if _PRODUCT.search(text):
        return "product_campaign"
    if _EDUCATION.search(text):
        return "education_series"
    if _NEWS.search(text):
        return "news_highlight"
    return "original_film"


def build_department_plan(
    prompt: str,
    *,
    topic_kind: str = "",
    enabled_capabilities: set[str] | None = None,
) -> dict[str, Any]:
    """Build a dependency-ordered plan and honestly mark unavailable specialists."""
    mode = detect_production_mode(prompt, topic_kind)
    capabilities = enabled_capabilities or set()
    research_enabled = os.environ.get("CINEMA_DEEP_RESEARCH_ENABLED", "1").casefold() not in {"0", "false", "no"}
    plan: list[dict[str, Any]] = []
    for department in DEPARTMENTS:
        active = True
        reason = "required for the production workflow"
        if department.key == "research_methodologist":
            active = research_enabled
            reason = "research plan is part of the default production path" if active else "deep research disabled by configuration"
        elif department.key == "deep_research_analyst":
            active = research_enabled
            reason = "bounded multi-source deep research is part of the default production path" if active else "deep research disabled by configuration"
        elif department.key == "research_synthesizer":
            active = research_enabled
            reason = "research synthesis is part of the default production path" if active else "deep research disabled by configuration"
        elif department.key in {"trend_intelligence", "social_intelligence"}:
            active = bool(re.search(r"\b(trend|viral|competitor|creator|reference research)\b", prompt, re.I))
            reason = "activated by trend/competitor research request" if active else "not requested; no unverified trend claims will be made"
        elif department.key == "reference_analyst":
            active = bool(re.search(r"\b(reference|analyse this video|analyze this video)\b", prompt, re.I))
            reason = "reference analysis requested" if active else "no reference media supplied"
        elif department.key == "research_librarian":
            intelligence_enabled = os.environ.get("CINEMA_INTELLIGENCE_ENABLED", "1").casefold() not in {"0", "false", "no"}
            active = mode == "market_update" or intelligence_enabled or bool(re.search(r"\b(research|current|latest|today|competitor)\b", prompt, re.I))
            reason = "bounded creative/subject research is part of the default production path" if active else "external research disabled for this job"
        elif department.key == "product_intelligence":
            active = mode == "product_campaign"
            reason = "product inspection required" if active else "not a product campaign"
        elif department.key == "asset_researcher":
            active = True
            reason = "asset search is part of production; availability and rights are checked per asset"
        elif department.key == "cgi_supervisor":
            active = True
            reason = "choose CGI only when a compatible provider/worker is available"
        elif department.key == "performance_analyst":
            active = "analytics" in capabilities
            reason = "authorized analytics connector available" if active else "pending authorized platform analytics; no performance data is assumed"
        elif department.capability not in {"local", "evidence_review"} and department.optional:
            active = department.capability in capabilities
            reason = "capability configured" if active else f"pending capability: {department.capability}"
        plan.append({
            **asdict(department),
            "dependencies": list(department.dependencies),
            "status": "planned" if active else "not_configured",
            "activation_reason": reason,
        })
    return {"schema_version": 1, "mode": mode, "departments": plan}



def evidence_preflight(subject: str, research_context: str = "") -> dict[str, Any]:
    """Return a conservative evidence inventory; never certify truth from snippets."""
    context = str(research_context or "")
    urls = sorted(set(re.findall(r"https?://[^\s)\]]+", context)))
    numeric_claims = re.findall(r"(?<!\w)\d+(?:[,.]\d+)?\s?(?:%|bps?|USD|INR|EUR|GBP|million|billion|trillion)?", str(subject or ""), re.I)
    return {
        "review_type": "evidence_preflight",
        "source_urls_seen": len(urls),
        "source_domains": sorted({re.sub(r"^https?://(?:www\.)?", "", url).split("/")[0] for url in urls})[:12],
        "specific_numeric_claims_in_brief": len(numeric_claims),
        "research_context_available": bool(context.strip()),
        "decision": "source_context_available_but_claims_require_primary_source_validation" if context.strip() else "no_external_evidence_available_do_not_present_unverified_specifics_as_facts",
    }

class AgentCoordinator:
    """Record actual specialist execution against the approved department plan."""

    def __init__(
        self,
        job_id: str,
        plan: dict[str, Any],
        *,
        clock: Callable[[], float] = time.time,
        auto_flush: bool = False,
        manifest_path: str | Path = "out/agent_manifest.json",
    ):
        self.job_id = str(job_id or "local")
        self.plan = plan
        self.clock = clock
        self.auto_flush = auto_flush
        self.manifest_path = Path(manifest_path)
        self.started_at = self.clock()
        self.records: list[dict[str, Any]] = []
        self._status = {item["key"]: item["status"] for item in plan.get("departments", [])}

    @staticmethod
    def _summary(value: Any) -> dict[str, Any]:
        if value is None:
            return {"result_type": "none"}
        if isinstance(value, dict):
            return {"result_type": "object", "keys": sorted(str(key) for key in value.keys())[:40]}
        if isinstance(value, (list, tuple)):
            return {"result_type": "list", "items": len(value)}
        return {"result_type": type(value).__name__}

    def run(self, department_key: str, handler: Callable[[], Any]) -> Any:
        department = DEPARTMENT_BY_KEY.get(department_key)
        if department is None:
            raise KeyError(f"Unknown production department: {department_key}")
        current = self._status.get(department_key, "planned")
        if current == "not_configured":
            raise RuntimeError(f"Department {department_key} is not configured for this job")
        unmet = [key for key in department.dependencies if self._status.get(key) != "completed"]
        if unmet:
            raise RuntimeError(f"Department {department_key} has failed dependencies: {', '.join(unmet)}")
        started = self.clock()
        record = {
            "department": department_key,
            "name": department.name,
            "status": "running",
            "started_at": started,
        }
        try:
            result = handler()
            record.update({
                "status": "completed",
                "finished_at": self.clock(),
                "duration_ms": max(0, round((self.clock() - started) * 1000)),
                "output": self._summary(result),
            })
            self._status[department_key] = "completed"
            self.records.append(record)
            self._persist_if_enabled()
            return result
        except Exception as error:
            record.update({
                "status": "failed",
                "finished_at": self.clock(),
                "duration_ms": max(0, round((self.clock() - started) * 1000)),
                "error_type": type(error).__name__,
                "error": str(error)[:500],
            })
            self._status[department_key] = "failed"
            self.records.append(record)
            self._persist_if_enabled()
            raise

    def mark_skipped(self, department_key: str, reason: str) -> None:
        if department_key not in DEPARTMENT_BY_KEY:
            raise KeyError(f"Unknown production department: {department_key}")
        self._status[department_key] = "skipped"
        self.records.append({
            "department": department_key,
            "name": DEPARTMENT_BY_KEY[department_key].name,
            "status": "skipped",
            "reason": str(reason)[:300],
        })
        self._persist_if_enabled()

    def _persist_if_enabled(self) -> None:
        if self.auto_flush:
            self.write(self.manifest_path)

    def manifest(self) -> dict[str, Any]:
        # A department may run more than once (for example, asset research per
        # scene). Report unique specialist departments separately from task
        # invocations so repeated calls never inflate the agent count.
        completed_keys = {
            key for key, status in self._status.items() if status == "completed"
        }
        failed_keys = {
            key for key, status in self._status.items() if status == "failed"
        }
        skipped_keys = {
            key for key, status in self._status.items() if status == "skipped"
        }
        completed_invocations = sum(1 for item in self.records if item["status"] == "completed")
        failed_invocations = sum(1 for item in self.records if item["status"] == "failed")
        skipped_invocations = sum(1 for item in self.records if item["status"] == "skipped")
        departments = [
            {**item, "status": self._status.get(item["key"], item.get("status", "planned"))}
            for item in self.plan.get("departments", [])
        ]
        return {
            "schema_version": 2,
            "job_id": self.job_id,
            "mode": self.plan.get("mode", "original_film"),
            "started_at": self.started_at,
            "finished_at": self.clock(),
            "departments": departments,
            "execution": self.records,
            "summary": {
                "completed": len(completed_keys),
                "failed": len(failed_keys),
                "skipped": len(skipped_keys),
                "completed_invocations": completed_invocations,
                "failed_invocations": failed_invocations,
                "skipped_invocations": skipped_invocations,
                "not_configured": sum(1 for value in self._status.values() if value == "not_configured"),
                "pending": sum(1 for value in self._status.values() if value == "planned"),
                "unique_departments_total": len(self._status),
            },
        }

    def write(self, path: str | Path = "out/agent_manifest.json") -> dict[str, Any]:
        manifest = self.manifest()
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        temporary = target.with_suffix(target.suffix + ".tmp")
        temporary.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
        temporary.replace(target)
        return manifest
