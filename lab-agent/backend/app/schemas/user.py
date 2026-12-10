from typing import Any

from pydantic import BaseModel, ConfigDict


class UserResponse(BaseModel):
    """获取用户信息的返回参数"""
    id: int
    username: str
    name: str
    role: str
    email: str | None = None
    phone: str | None = None
    avatar: str | None = None
    status: int
    # 允许类从普通对象获取数据。
    # 可以继续把model_config看作一张“设置表”，里面可以同时填写多项设置：ConfigDict原来填写这个配置表
    # from_attributes表示允许配置的属性，from_attributes=True意思是允许从对象获取属性，除此之外还有extra="forbid"，不允许传入模型没设定的字段等等
    model_config = ConfigDict(from_attributes=True)


class UserUpdateRequest(BaseModel):
    """更新用户信息的请求参数"""
    name: str | None = None
    email: str | None = None
    phone: str | None = None
    avatar: str | None = None
    role: str | None = None
    status: int | None = None


class PasswordUpdateRequest(BaseModel):
    """修改密码的请求参数"""
    old_password: str
    new_password: str


class PageResponse(BaseModel):
    """分页的返回结果"""
    list: Any = []
    total: int = 0


class UserCreateRequest(BaseModel):
    """管理员新增用户请求参数"""
    username: str
    password: str = "123"
    name: str | None = None
    email: str | None = None
    phone: str | None = None
    avatar: str | None = None
    role: str = "student"
    status: int = 1
