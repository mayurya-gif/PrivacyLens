from dataclasses import asdict

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from api.database import get_db
from api.models.expansion import BreachEmail, BreachResult
from api.services.breach_monitor import (
    check_breaches_for_email,
    encrypt_email,
    hash_email,
    mask_email,
    upsert_breach_results,
)

router = APIRouter(prefix="/breaches", tags=["breaches"])


class RegisterEmailBody(BaseModel):
    email: str
    device_token: str = Field(alias="deviceToken")

    model_config = {"populate_by_name": True}


@router.post("/register-email")
async def register_email_for_breach_monitoring(
    body: RegisterEmailBody,
    db: AsyncSession = Depends(get_db),
):
    email_hash = hash_email(body.email)
    email_masked = mask_email(body.email)
    email_encrypted = encrypt_email(body.email)

    stmt = (
        insert(BreachEmail)
        .values(
            device_token=body.device_token,
            email_hash=email_hash,
            email_masked=email_masked,
            email_encrypted=email_encrypted,
            verified=True,
        )
        .on_conflict_do_nothing(index_elements=["device_token", "email_hash"])
    )
    await db.execute(stmt)

    breaches = await check_breaches_for_email(body.email)
    await upsert_breach_results(email_hash, breaches, db)
    await db.commit()

    return {
        "emailMasked": email_masked,
        "breachCount": len(breaches),
        "breaches": [
            {
                "breachName": b["breach_name"],
                "breachDate": b["breach_date"].isoformat() if b.get("breach_date") else None,
                "dataClasses": b.get("data_classes", []),
                "isSensitive": b.get("is_sensitive", False),
            }
            for b in breaches[:5]
        ],
    }


@router.get("/results")
async def get_breach_results(
    device_token: str = Query(alias="deviceToken"),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(
            BreachResult.breach_name,
            BreachResult.breach_date,
            BreachResult.data_classes,
            BreachResult.is_sensitive,
            BreachResult.first_detected,
            BreachEmail.email_masked,
        )
        .join(BreachEmail, BreachEmail.email_hash == BreachResult.email_hash)
        .where(BreachEmail.device_token == device_token)
        .order_by(BreachResult.is_sensitive.desc(), BreachResult.first_detected.desc())
    )
    rows = result.all()
    return [
        {
            "breachName": row.breach_name,
            "breachDate": row.breach_date.isoformat() if row.breach_date else None,
            "dataClasses": row.data_classes or [],
            "isSensitive": row.is_sensitive,
            "firstDetected": row.first_detected.isoformat(),
            "emailMasked": row.email_masked,
        }
        for row in rows
    ]
