"""Open-source OpenAI-compatible AI disaster assistant with PostgreSQL & live alert grounding."""

from __future__ import annotations

import logging
import re
from typing import Any

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.models import District
from app.schemas.api_schemas import (
    AssistantChatRequest,
    AssistantChatResponse,
    PredictionRequest,
)
from app.services.analytics_service import get_district_statistics, get_overview_statistics
from app.services.live_alerts_service import get_live_alerts
from app.services.ml_service import get_model_metadata, run_experimental_prediction


logger = logging.getLogger("ndi_crp.assistant")

ASSISTANT_DISCLAIMER = (
    "AI Assistant responses summarize NDI-CRP PostgreSQL records, ML explanations, and relayed NDRRMA/DHM feeds. "
    "For life-safety emergencies in Nepal, always follow official NDRRMA (bipadportal.gov.np) and DHM advisories."
)


def _extract_matching_districts(message: str, districts: list[District], explicit_id: int | None) -> list[District]:
    matched: list[District] = []
    if explicit_id is not None:
        for d in districts:
            if d.id == explicit_id:
                matched.append(d)
                break
    msg_lower = message.lower()
    for d in districts:
        if d in matched:
            continue
        name = d.name_en.lower()
        if re.search(rf"\b{re.escape(name)}\b", msg_lower):
            matched.append(d)
    return matched[:3]


def _build_grounded_context(db: Session, req: AssistantChatRequest) -> dict[str, Any]:
    """Gather verified overview KPIs, mentioned district statistics/ML tiers, and live alerts."""
    overview = get_overview_statistics(db)
    all_districts = list(db.scalars(select(District)).all())
    matched_districts = _extract_matching_districts(req.message, all_districts, req.district_id)

    district_stats_list = get_district_statistics(db)
    top_5_districts = [
        f"{d.district_name} ({d.total_incidents} total: {d.flood_count} Flood, {d.landslide_count} Landslide)"
        for d in district_stats_list[:5]
    ]

    matched_details: list[dict[str, Any]] = []
    current_month = 7  # Default monsoon peak if month not specified; use current month from request context
    from datetime import datetime, timezone
    current_month = datetime.now(timezone.utc).month

    for d in matched_districts:
        dstat = next((item for item in district_stats_list if item.district_id == d.id), None)
        pred_summary: dict[str, Any] = {}
        try:
            pred = run_experimental_prediction(
                db,
                PredictionRequest(district_id=d.id, month=current_month, use_latest_station_if_omitted=True),
            )
            if pred is not None:
                pred_summary = {
                    "month": current_month,
                    "predicted_tier": pred.predicted_tier,
                    "probabilities": pred.class_probabilities,
                    "station_status": pred.station_indicator.rule_based_status,
                }
        except Exception:
            pred_summary = {}

        matched_details.append(
            {
                "district_id": d.id,
                "name": d.name_en,
                "province": d.province_name,
                "total_incidents": dstat.total_incidents if dstat else 0,
                "flood_count": dstat.flood_count if dstat else 0,
                "landslide_count": dstat.landslide_count if dstat else 0,
                "deaths": dstat.total_deaths if dstat else 0,
                "ml_current_month_profile": pred_summary,
            }
        )

    live_alerts = get_live_alerts(db)
    danger_items = [
        f"{a.title} ({a.district_name or 'Nepal'}, Water: {a.water_level_m}m / Danger: {a.danger_level_m}m)"
        for a in live_alerts.items
        if a.severity == "DANGER"
    ][:5]
    warning_items = [
        f"{a.title} ({a.district_name or 'Nepal'})"
        for a in live_alerts.items
        if a.severity == "WARNING"
    ][:5]

    model_meta = get_model_metadata()
    rf_metrics = model_meta.get("evaluation", {}).get("random_forest", {}).get("temporal_holdout", {})

    return {
        "overview": {
            "total_incidents": overview.total_incidents,
            "flood_incidents": overview.flood_incidents,
            "landslide_incidents": overview.landslide_incidents,
            "heavy_rainfall_incidents": overview.heavy_rainfall_incidents,
            "district_coverage": overview.district_coverage,
            "total_deaths": overview.total_deaths,
            "date_range": f"{overview.date_min} to {overview.date_max}",
        },
        "top_5_districts": top_5_districts,
        "matched_districts": matched_details,
        "live_alerts": {
            "is_live_feed": live_alerts.is_live_feed,
            "total_alerts": live_alerts.total_alerts,
            "danger_count": live_alerts.danger_count,
            "warning_count": live_alerts.warning_count,
            "top_danger": danger_items,
            "top_warning": warning_items,
        },
        "ml_model": {
            "selected_model": model_meta.get("selected_model"),
            "version": model_meta.get("model_version"),
            "temporal_accuracy": rf_metrics.get("accuracy"),
            "temporal_f1_macro": rf_metrics.get("f1_macro"),
        },
    }


def _build_fallback_reply(message: str, ctx: dict[str, Any]) -> str:
    """Generate a transparent, database-grounded answer when local Ollama/LLM is offline."""
    msg = message.lower()
    ov = ctx["overview"]
    la = ctx["live_alerts"]
    lines: list[str] = []

    if any(k in msg for k in ("alert", "warning", "danger", "live", "now", "happening", "river")):
        lines.append(
            f"Live Relayed Status ({'BIPAD/DHM Live Feed' if la['is_live_feed'] else 'Cached DB Snapshot'}): "
            f"{la['danger_count']} DANGER and {la['warning_count']} WARNING alerts/stations active right now."
        )
        if la["top_danger"]:
            lines.append("Top Danger Stations: " + "; ".join(la["top_danger"][:3]))
        if la["top_warning"]:
            lines.append("Recent Warnings: " + "; ".join(la["top_warning"][:3]))

    if ctx["matched_districts"]:
        for md in ctx["matched_districts"]:
            ml = md.get("ml_current_month_profile") or {}
            lines.append(
                f"{md['name']} ({md['province']}): {md['total_incidents']} historical incidents "
                f"({md['flood_count']} Flood, {md['landslide_count']} Landslide, {md['deaths']} fatalities). "
                + (
                    f"Month {ml.get('month')} experimental ML activity tier: {ml.get('predicted_tier')} "
                    f"(Station check: {ml.get('station_status')})."
                    if ml
                    else ""
                )
            )

    if any(k in msg for k in ("model", "random forest", "accuracy", "ml", "predict", "shap", "feature")):
        mlm = ctx["ml_model"]
        lines.append(
            f"Active ML Model: {mlm['selected_model']} ({mlm['version']}) trained on a leakage-free 2017–2026 "
            f"district-month panel. Unseen 2024–2026 temporal holdout accuracy is {mlm['temporal_accuracy']} "
            f"(Macro-F1: {mlm['temporal_f1_macro']})."
        )

    if not lines or any(k in msg for k in ("top", "district", "overview", "total", "summary", "how many")):
        lines.append(
            f"Nepal Historical Dataset ({ov['date_range']}): {ov['total_incidents']:,} cleaned incidents across "
            f"{ov['district_coverage']}/77 districts ({ov['landslide_incidents']:,} Landslides, "
            f"{ov['flood_incidents']:,} Floods, {ov['heavy_rainfall_incidents']:,} Heavy Rainfall). "
            f"Top 5 districts: {', '.join(ctx['top_5_districts'])}."
        )

    return "\n\n".join(lines)


def generate_assistant_reply(db: Session, req: AssistantChatRequest) -> AssistantChatResponse:
    """Query OpenAI-compatible open-source LLM (e.g. Ollama) with grounded context, or fall back cleanly."""
    settings = get_settings()
    ctx = _build_grounded_context(db, req)
    grounded_names = [m["name"] for m in ctx["matched_districts"]]

    system_prompt = (
        "You are NDI-CRP AI Assistant, a helpful Nepal Disaster Intelligence assistant. "
        "Reply clearly in the user's language (English or Romanized Nepali if asked in Nepali). "
        "Use ONLY the verified facts provided below; never fabricate statistics or future disaster guarantees. "
        "Remind users that official emergency warnings come from NDRRMA (bipadportal.gov.np) and DHM (dhm.gov.np).\n\n"
        f"VERIFIED PLATFORM CONTEXT:\n{ctx}"
    )

    messages: list[dict[str, str]] = [{"role": "system", "content": system_prompt}]
    for turn in req.history[-6:]:
        messages.append({"role": turn.role, "content": turn.content})
    messages.append({"role": "user", "content": req.message})

    endpoint = f"{settings.llm_base_url.rstrip('/')}/chat/completions"
    headers = {"Content-Type": "application/json"}
    if settings.llm_api_key:
        headers["Authorization"] = f"Bearer {settings.llm_api_key}"

    try:
        with httpx.Client(timeout=float(settings.llm_timeout_seconds)) as client:
            resp = client.post(
                endpoint,
                headers=headers,
                json={
                    "model": settings.llm_model,
                    "messages": messages,
                    "temperature": 0.2,
                    "max_tokens": 500,
                },
            )
            resp.raise_for_status()
            data = resp.json()
            reply_text = str(data["choices"][0]["message"]["content"]).strip()
            return AssistantChatResponse(
                reply=reply_text,
                provider_used=f"openai_compatible ({settings.llm_base_url})",
                model_name=str(data.get("model") or settings.llm_model),
                grounded_districts=grounded_names,
                live_danger_alerts_count=int(ctx["live_alerts"]["danger_count"]),
                setup_hint=None,
                disclaimer=ASSISTANT_DISCLAIMER,
            )
    except Exception as exc:
        logger.info("Open-source LLM endpoint unavailable (%s); using grounded database fallback.", exc)
        fallback_text = _build_fallback_reply(req.message, ctx)
        return AssistantChatResponse(
            reply=fallback_text,
            provider_used="grounded_database_fallback",
            model_name="NDI-CRP Grounded Analytical Engine",
            grounded_districts=grounded_names,
            live_danger_alerts_count=int(ctx["live_alerts"]["danger_count"]),
            setup_hint=(
                "To enable conversational open-source LLM responses locally (Llama 3.2 / Qwen 2.5), install Ollama "
                "(`winget install Ollama.Ollama`), run `ollama pull llama3.2`, and start `ollama serve`."
            ),
            disclaimer=ASSISTANT_DISCLAIMER,
        )
