from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException


class AppNotFoundError(Exception):
    def __init__(self, bundle_id: str):
        self.bundle_id = bundle_id
        super().__init__(f"App not found: {bundle_id}")


class AnalysisError(Exception):
    def __init__(self, message: str):
        self.message = message
        super().__init__(message)


async def app_not_found_handler(_request: Request, exc: AppNotFoundError) -> JSONResponse:
    return JSONResponse(
        status_code=404,
        content={"error": "not_found", "message": str(exc), "bundleId": exc.bundle_id},
    )


async def analysis_error_handler(_request: Request, exc: AnalysisError) -> JSONResponse:
    return JSONResponse(
        status_code=500,
        content={"error": "analysis_failed", "message": exc.message},
    )


async def unhandled_error_handler(_request: Request, exc: Exception) -> JSONResponse:
    if isinstance(exc, (HTTPException, StarletteHTTPException)):
        raise exc
    return JSONResponse(
        status_code=500,
        content={"error": "internal_error", "message": "An unexpected error occurred."},
    )
