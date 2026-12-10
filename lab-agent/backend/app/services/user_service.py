from sqlalchemy import or_
from sqlalchemy.orm import Session
from app.common.exceptions import BusinessException
from app.models.user import User
from app.schemas.user import UserResponse, UserUpdateRequest, PasswordUpdateRequest, PageResponse, UserCreateRequest
from app.utils.password import verify_password, hash_password


def get_user_info(user: User) -> UserResponse:
    return UserResponse.model_validate(user)


def update_user_info(db: Session, user: User, data: UserUpdateRequest):
    """用户自行变更"""
    user_dict = data.model_dump(exclude_none=True,exclude={"role", "status", "password"})  # pydatic对象转换成字典
    for field, value in user_dict.items():
        # setattr用于通过属性名字符串，设置对象的属性值。如果属性名不存在，会自动创建
        setattr(user, field, value)
    db.commit()
    db.refresh(user)
    return UserResponse.model_validate(user)


def update_password(db: Session, user: User, data: PasswordUpdateRequest):
    if not verify_password(data.old_password, user.password):
        raise BusinessException(message="原密码错误")
    if data.old_password == data.new_password:
        raise BusinessException(message="新密码不能与原密码相同")
    user.password = hash_password(data.new_password)
    db.commit()


def get_user_page_list(db: Session, page: int, page_size: int, keywords: str | None = None):
    """按关键词筛选用户，分页返回用户列表，同时返回符合条件的总人数。"""
    # 返回的是query查询对象
    query = db.query(User)
    if keywords:
    # select * from user where username like '%张%' or name like '%张%';
        query = query.filter(
            # or_把两个条件组合成SQL的OR,ilike表示不区分大小写的模糊匹配
            or_(User.username.ilike(f"%{keywords}%"), User.name.ilike(f"%{keywords}%"))
        )
    total = query.count()
    items = (
        query.order_by(User.id.desc())
        .offset((page - 1) * page_size)     #offset(...)：跳过前面各页的数据。
        .limit(page_size)                   #limit(page_size)：最多取一页。
        .all()                              #.all()：执行查询，得到 User 对象列表。
    )
    return PageResponse(
        list=[UserResponse.model_validate(item) for item in items], total=total
    )


def create_user(db: Session, data: UserCreateRequest):
    """管理员新增用户"""
    exist = db.query(User).filter(User.username == data.username).first()
    if exist:
        raise BusinessException(message="账号已存在")

    user = User(
        username=data.username,
        password=hash_password(data.password),
        name=data.name or data.username,
        role=data.role,
        email=data.email,
        phone=data.phone,
        avatar=data.avatar,
        status=data.status,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return UserResponse.model_validate(user)

def update_user(db: Session, user_id: int, data: UserUpdateRequest):
    """管理员更新用户"""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise BusinessException(message="用户不存在")
    payload = data.model_dump(exclude_none=True)
    for filed, value in payload.items():
        setattr(user, filed, value)
    db.commit()
    db.refresh(user)
    return UserResponse.model_validate(user)

def delete_user(db: Session, user_id: int, currut_user: User):
    """管理员删除用户"""
    if user_id == currut_user.id:
        raise BusinessException(message="不能删除当前登录的账号")
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise BusinessException(message="用户不存在")
    db.delete(user)
    db.commit()
