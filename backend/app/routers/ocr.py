from fastapi import APIRouter, Request

from ..services import ocr

router = APIRouter(prefix="/api/ocr", tags=["ocr"])


@router.post("")
async def read_label(request: Request):
    # Raw image body (Content-Type: image/jpeg) so we don't need python-multipart yet.
    return ocr.read_label(await request.body())
