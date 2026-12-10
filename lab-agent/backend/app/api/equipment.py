from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.common.response import Response
from app.database import get_db
from app.dependencies.auth import get_current_admin, get_current_user
from app.schemas.equipment import EquipmentCreateRequest, EquipmentUpdateRequest
from app.services import equipment_service

router = APIRouter(prefix="/equipment", tags=["设备管理接口"])


# 固定路径/list：路径内容写死，请求时必须匹配这个名称。
@router.get("/list", dependencies=[Depends(get_current_user)])
def get_equipment_list(
        page: int = Query(1, ge=1),
        page_size: int = Query(10, ge=1, le=100),
        keywords: str | None = None,
        lab_id: int | None = None,
        db: Session = Depends(get_db)
):
    res = equipment_service.get_equipment_page_list(db, page, page_size, keywords,lab_id)
    return Response.success(data=res)


@router.post("", dependencies=[Depends(get_current_admin)])
def create_equipment(
        data: EquipmentCreateRequest,
        db: Session = Depends(get_db)
):
    res = equipment_service.create_equipment(db, data)
    return Response.success(data=res)


# 动态路径/{equipment_id}：用 {参数名} 表示可以变化的部分。
@router.put("/{equipment_id}", dependencies=[Depends(get_current_admin)])
def update_equipment(
        data: EquipmentUpdateRequest,
        equipment_id: int,
        db: Session = Depends(get_db),
):
    res = equipment_service.update_equipment(db, equipment_id, data)
    return Response.success(data=res)


@router.delete("/{equipment_id}", dependencies=[Depends(get_current_admin)])
def delete_equipment(
        equipment_id: int,
        db: Session = Depends(get_db),
):
    equipment_service.delete_equipment(db, equipment_id)
    return Response.success(message='删除成功')

# 同一种请求方法下，固定路径放前面，动态路径放后面。为什么？
# 假设有两个GET请求 /equipment/list和/equipment/{equipment_id}，如果后者在前，当请求为GET /equipment/list时，会优先匹配/equipment/{equipment_id}，把list识别为动态路径{equipment_id}，
# 而list不符合路径参数 equipment_id 声明的类型，就会报错，返回 422 参数校验错误
