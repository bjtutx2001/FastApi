from sqlalchemy.orm import sessionmaker, DeclarativeBase, Mapped, mapped_column
from sqlalchemy import create_engine, DateTime
from app.config import settings
from datetime import datetime

engine = create_engine(settings.DATABASE_URL)

# 初始化数据库会话工厂,工厂？因为它可以按照提前设置好的配置，批量创建具有相同配置的数据库会话。
SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False
)


def get_db():
    # 这里通过__call__方法实现了对象调用，会产生会话对象db
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ORM对象关系映射，实现面对对象的程序代码和关系型数据库之间建立自动转换的桥梁
# Mapped 是 SQLAlchemy 提供的一种泛型类型注解，用于声明某个属性是 ORM 映射属性，并标注其 Python 数据类型。例如id: Mapped[int]说明这个属性是ORM映射属性，属性类型是int，Mapped[int]对应于SQLAlchemy类型Integer，也就是数据库的int类型
# mapped_column() 是用于声明和配置数据库映射字段的函数。
# 继承自DeclarativeBase，SQLAlchemy 就会为这个基类自动准备 metadata 和 ORM 注册器 registry，后面继承自Base的类都会共享这个metadata
# 如果A和B两个类继承自DeclarativeBase，那他们就不贡献metadata，如果a继承自DeclarativeBase，而b，c，d继承自a那么，abcd都共享metadata，
class Base(DeclarativeBase):            #DeclarativeBase是SQLAlchemy 提供的声明式基类提供 ORM 自动映射机制
    id: Mapped[int] = mapped_column(
        primary_key=True, autoincrement=True, comment="主键id",sort_order=-1      #sort_order值越小，数据库创建后字段越靠前
    )
    create_time: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.now, comment='创建时间'
    )
    update_time: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.now, onupdate=datetime.now, comment='更新时间'
    )
#这里将datetime.now传给默认值属性，意思是把获取当前时间这个方法传给默认值，而不是直接调用获取当前时间，如果写datetime.now()那么定义类的时候，默认值就已经生成了，并且不会在变化
#这里有一个非常重要的区别：把方法当做对象传递（不加()）和直接执行方法（加()）

