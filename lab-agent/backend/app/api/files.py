import os
import uuid
from time import time
import shutil
from fastapi import APIRouter, UploadFile, File, Depends
from pathlib import Path
from app.common.exceptions import BusinessException
from app.common.response import Response
from app.config import ALLOWED_EXTENSIONS, MAX_FILE_SIZE, UPLOAD_DIR
from app.dependencies.auth import get_current_user
from app.schemas.file import FileResponse

router = APIRouter(prefix="/files",tags=["文件管理接口"])

@router.post("/upload",dependencies=[Depends(get_current_user)])
def upload_files(file: UploadFile = File(...)):
    """
    文件上传接口
    :param file:
    :return:
    """
    if not file.filename:
        raise BusinessException(message='文件名不能为空')

    #获取原始文件名
    original_name = os.path.basename(file.filename)
    #获取文件后缀
    ext = Path(original_name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise BusinessException(message=f'不支持的文件格式：{ext}')
    #校验文件大小
    if file.size and file.size > MAX_FILE_SIZE:
        raise BusinessException(message=f'文件不能超过{MAX_FILE_SIZE // 1024 // 1024} MB')
    #设置唯一文件名，如果不重命名，后续用户上传重复文件会覆盖原文件
    disk_name = f'{int(time() * 1000)}_{uuid.uuid4().hex[:8]}{ext}'
    # 文件存储的实际路径
    save_path = UPLOAD_DIR / disk_name
    #流式存储文件
    with open(save_path, 'wb') as f:
        shutil.copyfileobj(file.file, f)

    return Response.success(
        message='文件上传成功',
        data=FileResponse(
            original_name = original_name,
            disk_name = disk_name,
            size = file.size,
            url=f'/uploads/{disk_name}'
        )
    )

