from app.database import Base
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import String

# 在 SQLAlchemy 的常规声明式 ORM 模型中，一个 ORM 模型类通常只对应一张数据库表。
# 不能通过同一个 User 类，直接让 Base.metadata.create_all() 创建多张不同名称的数据表。
class User(Base):
    # 表配置
    # __tablename__和__table_args__都是SQLAlchemy预先规定好的特殊类属性名称，SQLAlchemy在进行声明式映射时，会主动查找并解析这些属性。
    __tablename__ = 'users'  # 表名
    __table_args__ = {"comment": '用户信息表'}  # 一些其他信息，comment表示表注释
    # 字段配置
    username: Mapped[str] = mapped_column('username',String(50), comment="账号", nullable=False)      #第一个属性是自定义映射的表字段名字，不写就默认是类属性
    password: Mapped[str] = mapped_column(String(255), comment="密码", nullable=False)
    name: Mapped[str] = mapped_column(String(50), comment="名称", nullable=False)
    role: Mapped[str] = mapped_column(
        String(50), comment="角色：student-学生，admin-管理员", nullable=False
    )
    email: Mapped[str | None] = mapped_column(String(50), comment="邮箱")
    phone: Mapped[str | None] = mapped_column(String(50), comment="手机号")
    avatar: Mapped[str | None] = mapped_column(String(50), comment="头像")
    status: Mapped[int] = mapped_column(default=1, comment="状态：0-禁用，1-正常")
