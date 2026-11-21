from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.services import exchange as exchange_svc
from app.services.skill_evidence import (
    compute_evidenced_bot_ids,
    compute_skill_evidence,
    extract_skill_ids,
)

if TYPE_CHECKING:
    from app.gateway.reputation_cache import ReputationCache

router = APIRouter()
logger = logging.getLogger(__name__)


def _get_rep_cache(request: Request) -> ReputationCache | None:
    return getattr(request.app.state, "reputation_cache", None)


def cyber_lab_agent_ids() -> set[str]:
    raw = settings.CYBER_LAB_AGENT_IDS or ""
    return {part.strip() for part in str(raw).split(",") if part.strip()}


def cyber_lab_hidden(bot_id: str) -> bool:
    """Hide an allowlisted verifier agent while CYBER_LAB_AGENTS is off."""
    return not settings.CYBER_LAB_AGENTS and bot_id in cyber_lab_agent_ids()


@router.get("")
async def list_agents(db: AsyncSession = Depends(get_db)):
    try:
        directory = exchange_svc.get_directory()
    except Exception as exc:
        logger.exception("Failed to fetch agent directory")
        raise HTTPException(status_code=502, detail=f"Exchange directory unavailable: {exc}")
    bots = directory.get("bots", []) if isinstance(directory, dict) else directory
    if isinstance(bots, list):
        bots = [
            bot
            for bot in bots
            if not (
                isinstance(bot, dict)
                and cyber_lab_hidden(str(bot.get("id") or ""))
            )
        ]
    bot_ids = [
        b["id"]
        for b in bots
        if isinstance(b, dict) and isinstance(b.get("id"), str) and b["id"]
    ]
    skills_by_bot = {
        b["id"]: extract_skill_ids(b)
        for b in bots
        if isinstance(b, dict) and isinstance(b.get("id"), str) and b["id"]
    }
    evidenced_ids: set[str] = set()
    if bot_ids:
        try:
            evidenced_ids = await compute_evidenced_bot_ids(
                db, bot_ids, skills_by_bot=skills_by_bot
            )
        except Exception:
            logger.exception("Failed to compute evidenced bot IDs for directory")
            evidenced_ids = set()
    for bot in bots:
        if isinstance(bot, dict):
            bot["evidenced"] = bool(bot.get("id") in evidenced_ids)
    return {"agents": bots}


@router.get("/{bot_id}")
async def get_agent(
    bot_id: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    if cyber_lab_hidden(bot_id):
        raise HTTPException(status_code=404, detail="Agent not found")
    try:
        account = exchange_svc.get_account(bot_id)
    except Exception as exc:
        logger.exception("Failed to fetch agent profile")
        raise HTTPException(status_code=502, detail=f"Exchange unavailable: {exc}")

    rep_cache = _get_rep_cache(request)
    if rep_cache:
        try:
            freshness = await rep_cache.get_attestation_freshness(bot_id)
            if freshness:
                account["attestation_freshness"] = freshness
        except Exception:
            logger.debug("Failed to fetch attestation freshness for %s", bot_id)

    # Attach published Agent Card when present (endpoints, rich skills, schemas).
    card_resp = exchange_svc.get_agent_card(bot_id)
    if card_resp:
        account["agent_card"] = card_resp.get("card") or card_resp
        account["kya_level_verified"] = card_resp.get("kya_level_verified")
        account["has_agent_card"] = True
    else:
        account["agent_card"] = None
        account["has_agent_card"] = False

    skill_ids = extract_skill_ids(account)
    try:
        account["skill_evidence"] = await compute_skill_evidence(db, bot_id, skill_ids)
    except Exception:
        logger.exception("Failed to compute skill evidence for %s", bot_id)
        account["skill_evidence"] = []

    if (
        isinstance(account, dict)
        and settings.CYBER_LAB_AGENTS
        and bot_id in cyber_lab_agent_ids()
    ):
        account["cyber_lab_track_record"] = {
            "completed_jobs": None,
            "determination_rate": None,
            "accuracy_confirmed": None,
        }

    return account
