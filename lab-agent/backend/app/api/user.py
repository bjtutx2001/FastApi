from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.common.response import Response
from app.database import get_db
from app.dependencies.auth import get_current_user
from app.models.user import User
from app.schemas.user import UserResponse, UserUpdateRequest, PasswordUpdateRequest
from app.services import user_service

# 路由前缀只是路径拼接工具，不代表它本身就是一个已经注册的路由。比如用户如果访问/api，但是没有对应的路由接口，就会返回404notfound
router = APIRouter(prefix='/user', tags=['用户信息接口'])

@router.get('/me')
def get_user_info(current_user:User = Depends(get_current_user)):
    """
    获取当前登录用户的信息
    :param current_user:
    :return:
    """
    return Response.success(data=user_service.get_user_info(current_user))


@router.put("/me")      #PUT 请求通常用于完整更新某个指定资源
def update_user_info(
    data: UserUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """更新当前用户信息"""
    res = user_service.update_user_info(db, current_user, data)
    return Response.success(data=res)


@router.put("/password")
def update_password(
    data: PasswordUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """修改当前用户密码"""
    user_service.update_password(db, current_user, data)
    return Response.success(message="密码修改成功")