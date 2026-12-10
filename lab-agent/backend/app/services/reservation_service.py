from datetime import datetime

from sqlalchemy.orm import Session
from app.common.exceptions import BusinessException
from app.models.equipment import Equipment
from app.models.lab import Lab
from app.models.reservation import Reservation
from app.models.user import User
from app.schemas.reservation import ReservationCreateRequest


#业务逻辑无非就是写一堆if判断数据的合法性
def CreateReservation(db:Session,current_user:User,data:ReservationCreateRequest) :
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


