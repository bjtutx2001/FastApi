from fastapi import APIRouter, Depends
from app.common.response import Response
from app.schemas.auth import LoginRequest, RegisterRequest
from sqlalchemy.orm import Session
from app.database import get_db
from app.services import auth_service

# 路由前缀只是路径拼接工具，不代表它本身就是一个已经注册的路由。比如用户如果访问/api，但是没有对应的路由接口，就会返回404notfound
router = APIRouter(prefix='/auth', tags=['权限验证接口'])

# 依赖注入最直观的理解：一个函数需要某种资源，但它不负责自己创建，而是告诉外部由谁提供，然后由外部把资源交给它。
#依赖注入传入的是一个可调用对象，可以是一个函数，也可以是的类和类对象（必须重写call方法，像调用函数一样调用类对象）
@router.post('/login')
def login(data:LoginRequest,db:Session = Depends(get_db)):
    """登录接口"""
    #将接口层与服务层拆开，接口层只负责接收请求和返回请求
    result = auth_service.login(db, data)
    # 这里虽然返回的是模型对象，但是普通接口返回Pydantic模型时，FastAPI会先把模型转换成适合JSON的数据，再构造HTTP响应。
    return Response.success(
        message='登录成功',
        data = result
    )

@router.post('/register')
def register(data:RegisterRequest,db:Session = Depends(get_db)):
    """注册接口"""
    auth_service.register(db, data)

    # 这里虽然返回的是模型对象，但是普通接口返回Pydantic模型时，FastAPI会先把模型转换成适合JSON的数据，再构造HTTP响应。
    return Response.success(
        message='注册成功'
    )