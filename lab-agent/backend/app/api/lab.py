from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.common.response import Response
from app.database import get_db
from app.dependencies.auth import get_current_admin
from app.schemas.lab import LabResponse, LabCreateRequest, LabUpdateRequest
from app.services import lab_service

router = APIRouter(prefix="/lab", tags=["实验室管理接口"])


# 固定路径/list：路径内容写死，请求时必须匹配这个名称。
@router.get("/list", dependencies=[Depends(get_current_admin)])
def get_lab_list(
        page: int = 1,
        page_size: int = 10,
        keywords: str | None = None,
        db: Session = Depends(get_db)
):
    res = lab_service.get_lab_page_list(db, page, page_size, keywords)
    return Response.success(data=res)


@router.post("", dependencies=[Depends(get_current_admin)])
def create_lab(
        data: LabCreateRequest,
        db: Session = Depends(get_db)
):
    res = lab_service.create_lab(db, data)
    return Response.success(data=res)


# 动态路径/{lab_id}：用 {参数名} 表示可以变化的部分。
@router.put("/{lab_id}", dependencies=[Depends(get_current_admin)])
def update_lab(
        data: LabUpdateRequest,
        lab_id: int,
        db: Session = Depends(get_db),
):
    res = lab_service.update_lab(db, lab_id, data)
    return Response.success(data=res)


@router.delete("/{lab_id}", dependencies=[Depends(get_current_admin)])
def delete_lab(
        lab_id: int,
        db: Session = Depends(get_db),
):
    res = lab_service.delete_lab(db, lab_id)
    return Response.success(message='删除成功')

# 同一种请求方法下，固定路径放前面，动态路径放后面。为什么？
# 假设有两个GET请求 /lab/list和/lab/{lab_id}，如果后者在前，当请求为GET /lab/list时，会优先匹配/lab/{lab_id}，把list识别为动态路径{lab_id}，
# 而list不符合路径参数 lab_id 声明的类型，就会报错，返回 422 参数校验错误
