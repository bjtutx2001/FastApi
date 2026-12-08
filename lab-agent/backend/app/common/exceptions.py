from fastapi import Request, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.common.response import Response


class BusinessException(Exception):
    """
    自定义业务异常
    继承 Python 的异常基类，使这个类可以被 raise 抛出、被 except 捕获
    """

    def __init__(self, message: str, code: int = 500):
        # 保存错误描述和业务错误码，供处理器读取
        self.message = message
        self.code = code
        # 初始化父类，让str(exc)等标准异常行为能获取错误描述
        super().__init__(message)

# 异步函数，调用异步会先得到一个协程对象，不会像普通函数一样直接执行完并返回响应。
# 句柄（handle）可以理解为：系统交给你的一份“资源凭证”，程序通过它找到并操作对应资源。
# handler	处理器、处理函数	负责处理某类事件或异常的函数
async def business_exception_handler(request: Request, exc: BusinessException):
    """自定义业务异常处理器"""
    return JSONResponse(
        status_code=200,
        content=Response.error(code=exc.code, message=exc.message).model_dump(),
    )
async def http_exception_handler(request: Request, exc: HTTPException):
    """Http异常处理器"""
    # HTTPException是用detail保存错误详情的,HTTPException.detail 可以保存字符串，也可以保存字典、列表等 JSON 数据：而自定义相应的message必须是字符串类，
    detail = exc.detail
    return JSONResponse(
        status_code=exc.status_code,
        headers=exc.headers,
        content=Response(
            code=exc.status_code,
            message=detail if isinstance(detail, str) else "请求失败",
            data=None if isinstance(detail, str) else detail
        ).model_dump(mode="json"),      #.model_dump() 是 Pydantic 模型的方法，用来把模型对象转换成 Python 字典。也就是把模型的字段名和值转换成字典的键值对
    )
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """参数异常处理器"""
    return JSONResponse(
        status_code=422,
        content=Response.error(code=422, message="请求参数校验错误").model_dump()
    )
async def global_exception_handler(request: Request, exc: Exception):
    """全局异常处理器"""
    return JSONResponse(
        status_code=500,
        content=Response.error(code=500, message="服务器内部错误").model_dump()
    )

