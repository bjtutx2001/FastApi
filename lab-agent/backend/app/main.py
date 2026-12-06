from fastapi import FastAPI
from app.database import Base, engine

# 导入用户模型，触发 ORM 映射及表结构注册
from app.models.user import User
# 必须导入User,倒入后会将User类添加到当前模块的命名空间,也就是执行User类的定义,而定义 User 类的过程，又会触发 SQLAlchemy 的自动映射和注册机制。
# print("导入前：", Base.metadata.tables.keys())
# print("导入后：", Base.metadata.tables.keys())

# metadata 是 SQLAlchemy 中用于集中管理数据库表结构的 MetaData 对象。
# 定义base类时SQLAlchemy 会为这个声明式基类建立相应的注册体系，其中就包含一个 MetaData 对象。可以将 metadata 理解为一个数据库表结构的登记中心。
# 由于User类继承自 Base，SQLAlchemy 在定义这些类时，会自动执行声明式映射，并将生成的 Table 对象注册到同一个 Base.metadata 中。
# 这里并不是父类直接获取了子类的所有属性，而是 SQLAlchemy 在创建子类时，主动将子类对应的表结构注册到了 metadata 中。
# Base.metadata 中保存的不只是 Base 自身的信息，而是整个声明式模型体系中已经注册的所有表结构信息。
# metadata	提供需要创建的所有表结构;create_all()	根据表结构生成并执行建表操作;engine	提供访问数据库的能力
Base.metadata.create_all(bind=engine)  # 自动创建数据库表

app = FastAPI()


@app.get("/")
def root():
    return {"message": "Hello FastAPI"}
