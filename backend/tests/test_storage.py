import io
import uuid

import pytest
from fastapi import UploadFile

from app.storage.provider import NeonStorageProvider, validate_image_upload


@pytest.mark.asyncio
async def test_neon_storage_presigned_upload_and_fetch() -> None:
    provider = NeonStorageProvider()
    content = b"\xff\xd8\xff\xe0" + b"\x00" * 200

    file = UploadFile(
        filename=f"cover-{uuid.uuid4().hex}.jpg",
        file=io.BytesIO(content),
        headers={"content-type": "image/jpeg"},
    )
    await validate_image_upload(file)
    key = await provider.upload(file, folder=f"packages/{uuid.uuid4().hex}")
    assert key.startswith("packages/")

    url = provider.get_url(key)
    assert url.startswith("https://")
    assert "X-Amz-Expires" in url
    assert f"/{provider.bucket}/" in url

    obj = provider.s3_client.get_object(Bucket=provider.bucket, Key=key)
    body = obj["Body"].read()
    assert body == content
    assert len(body) > 0
