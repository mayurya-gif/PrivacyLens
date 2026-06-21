from fastapi import APIRouter, Depends
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from api.database import get_db
from api.models.schemas import DeviceRegisterRequest
from api.models.threat_intel import DeviceToken

router = APIRouter(prefix="/devices", tags=["devices"])


@router.post("/register")
async def register_device(body: DeviceRegisterRequest, db: AsyncSession = Depends(get_db)):
    stmt = (
        insert(DeviceToken)
        .values(device_token=body.token)
        .on_conflict_do_nothing(index_elements=["device_token"])
    )
    await db.execute(stmt)
    await db.commit()
    return {"status": "registered"}
