from sqlalchemy import or_
from sqlalchemy.orm import Session
from app.common.exceptions import BusinessException
from app.models.lab import Lab
from app.models.equipment import Equipment
from app.schemas.lab import LabCreateRequest,LabResponse,LabUpdateRequest
from app.schemas.user import PageResponse



def get_lab_page_list(db: Session, page: int, page_size: int, keywords: str | None = None,status: int | None = None):
    """按关键词筛选实验室，分页返回实验室列表，同时返回符合条件的总实验室格式。"""
    # 返回的是query查询对象
    query = db.query(Lab)
    if keywords:
    # select * from Lab where Labname like '%物理实验室%'
        query = query.filter(
            or_(Lab.lab_name.ilike(f"%{keywords}%"), Lab.location.ilike(f"%{keywords}%"))
        )
    if status is not None:
        query = query.filter(Lab.status == status)
    total = query.count()
    items = (
        query.order_by(Lab.id.desc())
        .offset((page - 1) * page_size)     #offset(...)：跳过前面各页的数据。
        .limit(page_size)                   #limit(page_size)：最多取一页。
        .all()                              #.all()：执行查询，得到 Lab 对象列表。列表中的每一个元素都是ORM模型的实例对象
    )
    return PageResponse(
        list=[LabResponse.model_validate(item) for item in items], total=total
    )

def get_lab_detail(db: Session, lab_id: int):
    lab = db.query(Lab).filter(Lab.id == lab_id).first()
    if not lab:
        raise BusinessException('实验室不存在')
    return LabResponse.model_validate(lab)



def create_lab(db: Session, data: LabCreateRequest):
    """管理员新增实验室"""
    exist = db.query(Lab).filter(Lab.lab_name == data.lab_name).first()
    if exist:
        raise BusinessException(message="实验室已存在")

    # lab = Lab(
    #     lab_name = data.lab_name,
    #     location=data.location,
    #     capacity=data.capacity,
    #     open_time=data.open_time,
    #     close_time=data.close_time,
    #     description=data.description,
    #     img=data.img,
    #     status=data.status,
    # )
    data_dict = data.model_dump()
    lab=Lab(**data_dict)
    db.add(lab)
    db.commit()
    db.refresh(lab)
    return LabResponse.model_validate(lab)

def update_lab(db: Session, lab_id: int, data: LabUpdateRequest):
    """管理员更新实验室"""
    lab = db.query(Lab).filter(Lab.id == lab_id).first()
    if not lab:
        raise BusinessException(message="实验室不存在")

    payload = data.model_dump(exclude_none=True)
    if "lab_name" in payload:
        exists = (
            db.query(Lab)
            .filter(Lab.lab_name == payload["lab_name"], Lab.id != lab_id)
            .first()
        )
        if exists:
            raise BusinessException(message='实验室名称已存在')

    for filed, value in payload.items():
        setattr(lab, filed, value)
    db.commit()
    db.refresh(lab)
    return LabResponse.model_validate(lab)

def delete_lab(db: Session, Lab_id: int):
    """管理员删除实验室"""
    lab = db.query(Lab).filter(Lab.id == Lab_id).first()
    if not lab:
        raise BusinessException(message="实验室不存在")
    # 删除实验室前检查是否还有设备，避免外键约束导致服务器错误。
    if db.query(Equipment.id).filter(Equipment.lab_id == lab.id).first():
        raise BusinessException(message="实验室下仍有设备，请先删除或转移设备")
    db.delete(lab)
    db.commit()
