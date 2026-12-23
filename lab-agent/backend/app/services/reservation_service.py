from datetime import datetime
from sqlalchemy.orm import Session
from app.common.exceptions import BusinessException
from app.database import SessionLocal
from app.models.equipment import Equipment
from app.models.lab import Lab
from app.models.reservation import Reservation
from app.models.user import User
from app.schemas.reservation import ReservationCreateRequest, ReservationResponse
from app.schemas.user import PageResponse
import asyncio
import logging

logger = logging.getLogger(__name__)


#业务逻辑无非就是写一堆if判断数据的合法性
def create_reservation(
        db:Session,
        current_user:User,
        data:ReservationCreateRequest
) :
    """创建预约记录"""
    #判断传过来的数据是否合法
    #预约日期只能是未来      strftime是日期转字符串，strptime是字符串转日期
    now = datetime.now()
    now_date = now.strftime('%Y-%m-%d')   #获取当前日期
    now_time = now.strftime('%H:%M')
    if data.date < now_date:
        raise BusinessException(message='只能预约未来的时间段')
    #判断预约结束时间是否小于开始时间
    if data.end_time <= data.start_time:
        raise BusinessException(message='预约结束时间必须晚于开始时间')
    if data.date == now_date and data.start_time <= now_time:
        raise BusinessException(message='只能预约未来的时间段')
    #判断预约的实验室是否存在
    lab = db.query(Lab).filter(Lab.id == data.lab_id).first()
    if not lab:
        raise BusinessException(message='实验室不存在')
    #判断实验室是否开启
    if lab.status != 1:
        raise BusinessException(message='实验室未开放')
    #判断实验室的开放时间和用户的预约时间不匹配
    if lab.open_time and lab.open_time > data.start_time:
        raise BusinessException(message='预约时间不能早于实验室的开放时间')
    #判断实验室的结束时间和用户的预约结束时间是否匹配
    if lab.close_time and lab.close_time < data.end_time:
        raise BusinessException(message='结束时间不能晚于实验室的关闭时间')
    #如果预约了实验室设备，需要判断设备是否开放
    if data.equipment_id is not None:
        equipment=db.query(Equipment).filter(Equipment.id == data.equipment_id).first()
        if not equipment:
            raise BusinessException(message='实验设备不存在')
        if equipment.status != 1:
            raise BusinessException(message='实验设备正在维修')
    #实验室或者是实验设备是否是预约状态
    query = db.query(Reservation).filter(
        Reservation.lab_id == data.lab_id,
        Reservation.date == data.date,
        Reservation.status.in_([0,1]),  #0表示待审核，1表示已通过
        Reservation.start_time < data.end_time,     #这两个条件已经能筛选所有重合时间了，需要理解
        Reservation.end_time > data.start_time,
    )      #查询出的是同一个实验室、同一天、状态为审核或者已通过，并且与本次申请时间有重叠的预约记录
    if data.equipment_id is not None:       #如果预约的是设备,就查设备的预约
        query = query.filter(Reservation.equipment_id == data.equipment_id)
    else:           #如果没有设备，就查实验室的预约
        query = query.filter(Reservation.equipment_id.is_(None))
    if query.first():   #有结果，即查询到的时间存在冲突
        raise BusinessException(message='该时间段已经被预约')

    add_res = Reservation(
        user_id=current_user.id,
        lab_id=data.lab_id,
        equipment_id=data.equipment_id,
        start_time=data.start_time,
        end_time=data.end_time,
        date=data.date,
        remark=data.remark,
        status=0        #待审核
    )
    db.add(add_res)
    db.commit()

def get_reservation_page_list(
        db:Session,
        current_user:User,
        page:int,
        page_size:int,
        status:int | None = None
):
    """查询预约的记录"""
    query = db.query(Reservation)
    if current_user.role != 'admin':
        #学生的记录
        query = query.filter(Reservation.user_id == current_user.id)
    if status is not None:      #if A 会把空值None、空字符串、集合、列表和False和0判断为False，而if A is not None是严格要求不为None，其他的一律为False
        query = query.filter(Reservation.status == status)
    total = query.count()
    items = (
        query.order_by(Reservation.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    result = []
    for item in items:
        res = ReservationResponse.model_validate(item)
        res.user_name = item.user.name if item.user else None
        res.lab_name = item.lab.lab_name if item.lab else None
        res.equipment_name = item.equipment.name if item.equipment else None
        result.append(res)
    return PageResponse(list=result,total=total)

def cancel_reservation(
        db:Session,
        current_user:User,
        reservation_id:int
):
    """学生取消预约"""
    item = db.query(Reservation).filter(Reservation.id == reservation_id).first()
    if not item:
        raise BusinessException(message='预约记录不存在')
    if item.user_id != current_user.id:
        raise BusinessException(message='无权限',code=403)
    if item.status != 0:
        raise BusinessException(message='当前状态无法取消')
    # item是数据库查询返回的ORM模型实例，它对应数据库中的一条预约记录。修改item相当于修改数据库数据
    item.status = 3
    db.commit()

def audit_reservation(
        db:Session,
        reservation_id:int,
        status:int
):
    """管理员审核"""
    if status not in [1,2]:
        raise BusinessException(message='审核状态错误')
    item = db.query(Reservation).filter(Reservation.id == reservation_id).first()
    if not item:
        raise BusinessException(message='预约记录不存在')
    if item.status != 0:
        raise BusinessException(message='当前状态不支持审核')
    item.status = status
    db.commit()

def expire_pending_reservation():
    """批量取消过期预约"""
    db = SessionLocal()
    try:
        now = datetime.now()
        date = now.strftime('%Y-%m-%d')
        time = now.strftime('%H:%M')
        items = db.query(Reservation).filter(Reservation.status == 0).all()
        change = False
        for item in items:
            if item.date < date or (item.date == date and item.end_time <= time):
                item.status = 3
                change = True
        if change:
            db.commit()
    finally:
        db.close()

async def run_expire_scan():
    """扫描器"""
    while True:
        try:
            await asyncio.to_thread(expire_pending_reservation)
        except Exception:
            logger.exception("自动取消过期预约任务执行失败")
        await asyncio.sleep(60)         #一分钟扫描一次


