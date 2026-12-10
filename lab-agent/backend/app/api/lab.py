from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.common.response import Response
from app.database import get_db
from app.dependencies.auth import get_current_admin, get_current_user
from app.schemas.lab import LabResponse, LabCreateRequest, LabUpdateRequest
from app.services import lab_service

router = APIRouter(prefix="/lab", tags=["实验室管理接口"])


# 固定路径/list：路径内容写死，请求时必须匹配这个名称。
@router.get("/list", dependencies=[Depends(get_current_user)],summary='查询实验室列表')
def get_lab_list(
        page: int = Query(1, ge=1),
        page_size: int = Query(10, ge=1, le=100),
        keywords: str | None = None,
        status: int | None = None,
        db: Session = Depends(get_db)
):
    res = lab_service.get_lab_page_list(db, page, page_size, keywords,status)
    return Response.success(data=res)

@router.get("/{lab_id}", dependencies=[Depends(get_current_user)],summary='根据实验室id查询实验室信息')
def get_lab_detail(
        lab_id: int,
        db: Session = Depends(get_db)
):
    res = lab_service.get_lab_detail(db,lab_id)
    return Response.success(data=res)

@router.post("", dependencies=[Depends(get_current_admin)],summary='管理员创建实验室')
def create_lab(
        data: LabCreateRequest,
        db: Session = Depends(get_db)
):
    res = lab_service.create_lab(db, data)
    return Response.success(data=res)


# 动态路径/{lab_id}：用 {参数名} 表示可以变化的部分。
@router.put("/{lab_id}", dependencies=[Depends(get_current_admin)],summary='管理员更新实验室')
def update_lab(
        data: LabUpdateRequest,
        lab_id: int,
        db: Session = Depends(get_db),
):
    res = lab_service.update_lab(db, lab_id, data)
    return Response.success(data=res)


@router.delete("/{lab_id}", dependencies=[Depends(get_current_admin)],summary='管理员删除实验室')
def delete_lab(
        lab_id: int,
        db: Session = Depends(get_db),
):
    lab_service.delete_lab(db, lab_id)
    return Response.success(message='删除成功')

# 同一种请求方法下，固定路径放前面，动态路径放后面。为什么？
# 假设有两个GET请求 /lab/list和/lab/{lab_id}，如果后者在前，当请求为GET /lab/list时，会优先匹配/lab/{lab_id}，把list识别为动态路径{lab_id}，
# 而list不符合路径参数 lab_id 声明的类型，就会报错，返回 422 参数校验错误
