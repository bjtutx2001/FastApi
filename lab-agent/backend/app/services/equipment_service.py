from sqlalchemy.orm import Session, joinedload
from app.common.exceptions import BusinessException
from app.models.equipment import Equipment
from app.models.lab import Lab
from app.schemas.equipment import EquipmentCreateRequest,EquipmentResponse,EquipmentUpdateRequest
from app.schemas.user import PageResponse



def get_equipment_page_list(db: Session, page: int, page_size: int, keywords: str | None = None,lab_id: int |None = None):
    """按关键词筛选实验室，分页返回实验室列表，同时返回符合条件的总实验室格式。"""
    # 返回的是query查询对象，查询设备时，同时把设备关联的实验室对象加载出来。
    # options()用来配置本次查询如何加载ORM对象及其关联数据。接收的是“加载选项”，不是筛选条件
    query = db.query(Equipment).options(joinedload(Equipment.lab))
    if lab_id is not None:
        query = query.filter(Equipment.lab_id == lab_id)
    if keywords:
    # select * from Equipment where Equipmentname like '%物理实验室%'
        query = query.filter(
            Equipment.name.ilike(f"%{keywords}%")
        )
    total = query.count()
    items = (
        query.order_by(Equipment.id.desc())
        .offset((page - 1) * page_size)     #offset(...)：跳过前面各页的数据。
        .limit(page_size)                   #limit(page_size)：最多取一页。
        .all()                              #.all()：执行查询，得到 Equipment 对象列表。
    )
    result = []
    for item in items:
        data = EquipmentResponse.model_validate(item)
        data.lab_name = item.lab.lab_name if item.lab else None
        result.append(data)
    return PageResponse(
        #这里表格里没有lab_name字段，但是设备响应里有labneme(没有默认值)字段，会报错
        list=result, total=total
    )


def create_equipment(db: Session, data: EquipmentCreateRequest):
    """管理员新增实验室设备"""
    # 将重名检查限定在同一个实验室
    lab = db.query(Lab).filter(Lab.id == data.lab_id).first()
    if not lab:
        raise BusinessException(message="要添加设备的实验室不存在")
    exist = db.query(Equipment).filter(
        Equipment.lab_id == data.lab_id, Equipment.name == data.name
    ).first()
    if exist:
        raise BusinessException(message="实验室存在相同设备")

    # equipment = Equipment(
    #     equipment_name = data.equipment_name,
    #     location=data.location,
    #     capacity=data.capacity,
    #     open_time=data.open_time,
    #     close_time=data.close_time,
    #     description=data.description,
    #     img=data.img,
    #     status=data.status,
    # )
    data_dict = data.model_dump()
    equipment=Equipment(**data_dict)
    db.add(equipment)
    db.commit()
    db.refresh(equipment)
    res = EquipmentResponse.model_validate(equipment)
    res.lab_name = equipment.lab.lab_name if equipment.lab else None
    return res
                                    #需要改的设备         #需要改的信息
def update_equipment(db: Session, equipment_id: int, data: EquipmentUpdateRequest):
    """管理员更新实验室设备"""
    equipment = db.query(Equipment).filter(Equipment.id == equipment_id).first()
    if not equipment:
        raise BusinessException(message="设备不存在")

    payload = data.model_dump(exclude_none=True)
    lab_id = payload.get("lab_id",equipment.lab_id)
    name = payload.get("name",equipment.name)
    lab = db.query(Lab).filter(lab_id == Lab.id ).first()
    if not lab:
        raise BusinessException(message='实验室不存在')
    exist = (
        db.query(Equipment)
        .filter(
            Equipment.lab_id == lab_id,
            Equipment.name == name,
            Equipment.id != equipment_id
        ).first()
    )
    if exist:
        raise BusinessException(message='同一个实验室不能有两个同名设备')

    for filed, value in payload.items():
        setattr(equipment, filed, value)
    db.commit()
    db.refresh(equipment)
    res = EquipmentResponse.model_validate(equipment)
    res.lab_name = equipment.lab.lab_name if equipment.lab else None
    return res

def delete_equipment(db: Session, Equipment_id: int):
    """管理员删除实验室设备"""
    equipment = db.query(Equipment).filter(Equipment.id == Equipment_id).first()
    if not equipment:
        raise BusinessException(message="设备不存在")
    db.delete(equipment)
    db.commit()
