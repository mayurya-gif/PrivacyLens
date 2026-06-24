from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from api.database import get_db
from api.errors import AppNotFoundError
from api.services.analyzer import get_app_profile
from api.services.rights_requests import REQUEST_TYPES, generate_rights_template

router = APIRouter(prefix="/rights", tags=["rights"])


class RightsRequestBody(BaseModel):
    bundle_id: str = Field(alias="bundleId")
    request_type: str = Field(alias="requestType")
    user_name: str = Field(alias="userName")
    user_email: str = Field(alias="userEmail")

    model_config = {"populate_by_name": True}


@router.get("/types")
async def list_rights_request_types():
    return [
        {"id": "gdpr_access", "title": "GDPR — Access my data", "law": "GDPR Art. 15"},
        {"id": "gdpr_delete", "title": "GDPR — Delete my data", "law": "GDPR Art. 17"},
        {"id": "gdpr_portability", "title": "GDPR — Export my data", "law": "GDPR Art. 20"},
        {"id": "ccpa_know", "title": "CCPA — Know what you collect", "law": "CCPA §1798.110"},
        {"id": "ccpa_delete", "title": "CCPA — Delete my data", "law": "CCPA §1798.105"},
        {"id": "ccpa_opt_out", "title": "CCPA — Opt out of sale/sharing", "law": "CCPA §1798.120"},
    ]


@router.post("/generate")
async def generate_rights_request(body: RightsRequestBody, db: AsyncSession = Depends(get_db)):
    if body.request_type not in REQUEST_TYPES:
        raise HTTPException(status_code=400, detail=f"Invalid request type: {body.request_type}")

    profile = await get_app_profile(body.bundle_id, db)
    if profile is None:
        raise AppNotFoundError(body.bundle_id)

    template = generate_rights_template(
        request_type=body.request_type,
        user_name=body.user_name,
        user_email=body.user_email,
        app_name=profile.app_name,
        developer_name=profile.developer_name,
        privacy_policy_url=profile.privacy_policy_url,
    )

    return {
        "requestType": template.request_type,
        "title": template.title,
        "subject": template.subject,
        "body": template.body,
        "lawReference": template.law_reference,
        "recipientHint": template.recipient_hint,
        "appName": profile.app_name,
        "developerName": profile.developer_name,
        "privacyPolicyUrl": profile.privacy_policy_url,
    }
