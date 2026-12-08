from sqlalchemy.orm import Session
from app.common.exceptions import BusinessException
from app.models.user import User
from app.schemas.auth import LoginRequest, LoginResponse, RegisterRequest
from app.schemas.user import UserResponse
from app.utils.jwt import create_access_token
from app.utils.password import verify_password, hash_password


#服务层，负责实现怎么完成登录
def login(db: Session,data:LoginRequest):
    # 传入的是Python中定义的ORM模型类User，而不是数据库中的实际表名，User这个ORM模型类只能唯一对应一个表
    #根据用户名查询数据库，first表示取出第一个
    user = db.query(User).filter(User.username == data.username).first()

    #判断账号和密码是否正确
    if not user or not verify_password(data.password, user.password):
        # raise会抛出这个异常对象，中断当前执行流程。
        raise BusinessException(
            message="账号或密码错误",
            code=401,
        )
    #验证账号状态
    if user.status != 1:
        raise BusinessException(
            message="账号被禁用",
            code=403,
        )
    #创建token
    token = create_access_token(user.id)
    # model_validate() 是 Pydantic BaseModel 提供的类方法（classmethod）。
    #作用是接收外部数据，验证数据是否符合当前模型的字段定义，如果验证成功，就创建并返回一个 UserResponse 实例。
    # 传入的对象必须能够提供 UserResponse 中所有必填字段的属性，可以有额外属性，但额外属性默认会被忽略。
    return LoginResponse(
        token=token,user=UserResponse.model_validate(user)
    )
def register(db: Session, data: RegisterRequest) -> None:
    exists = db.query(User).filter(User.username == data.username).first()
    if exists:
        raise BusinessException(message="账号已存在")
    user = User(
        username=data.username,
        password=hash_password(data.password),
        name=data.name or data.username,
        role="student",         #管理员不允许注册
        status=1,
    )
    db.add(user)
    db.commit()
    # 从数据库重新读取该对象的数据可以获取数据库生成的 id、默认值等
    db.refresh(user)
