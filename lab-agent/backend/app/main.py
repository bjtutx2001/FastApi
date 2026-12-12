import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from starlette.staticfiles import StaticFiles
from app.config import UPLOAD_DIR
from app.database import Base, engine
from app.api import api
from app.common.exceptions import (
    BusinessException,
    business_exception_handler,
    http_exception_handler,
    validation_exception_handler,
    global_exception_handler,
)
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.cors import CORSMiddleware
from app.services import reservation_service



# 导入用户模型，触发 ORM 映射及表结构注册
from app.models.user import User
from app.models.lab import Lab
from app.models.equipment import Equipment
from app.models.reservation import Reservation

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


@asynccontextmanager    #异步上下文管理器
async def lifespan(app: FastAPI):
    task = asyncio.create_task(
        reservation_service.run_expire_scan()
    )  # 启动项目开启异步的扫描任务
    yield
    task.cancel()  # 关闭项目同时取消异步任务


# 建的是整个 FastAPI 应用程序的实例对象
app = FastAPI(
    title="Lab Agent API",
    description="智能体项目后端接口",
    version="1.0.0",
    lifespan=lifespan
)

#进行前后端跨域配置
#跨域配置解释：前后端跨域配置，就是允许浏览器中的前端页面，访问另一个“源”的后端接口。“源”由三部分组成：协议、主机、端口。其中任意一个不同，就属于跨域。
#这里虽然前后端都在电脑上，但端口不同，所以也是跨域。另外，localhost 和 127.0.0.1 也属于不同主机。
# 浏览器为了安全，会限制页面读取跨域请求的响应。后端可以通过 CORS 配置告诉浏览器：我允许哪些来源的前端访问我，允许哪些请求方法和请求头。
origins = [
	"http://localhost:5173",
	"http://127.0.0.1:5173"
]
app.add_middleware(
	CORSMiddleware,
	allow_origins=origins,        # 允许的前端源，不要直接写 ["*"]
	allow_credentials=True,       # ✅ 关键：允许前端携带 Authorization token
	allow_methods=["*"],          # 允许所有请求方法 GET POST PUT DELETE OPTIONS
	allow_headers=["*"]           # 允许所有请求头（包含Authorization）
)
app.include_router(api)

#注册自定义异常
app.add_exception_handler(BusinessException,business_exception_handler)
app.add_exception_handler(HTTPException, http_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(
    StarletteHTTPException,
    http_exception_handler,
)
app.add_exception_handler(Exception, global_exception_handler)  #全局异常

#挂载静态的文件访问目录
app.mount('/uploads', StaticFiles(directory=UPLOAD_DIR), name='uploads')
@app.get("/")
def root():
    return {"message": "Hello FastAPI"}
