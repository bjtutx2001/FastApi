from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.common.response import Response
from app.database import get_db
from app.dependencies.auth import get_current_user
from app.models.user import User
from app.dependencies.auth import get_current_admin
from app.schemas.user import UserResponse, UserUpdateRequest, PasswordUpdateRequest, UserCreateRequest
from app.services import user_service

# 路由前缀只是路径拼接工具，不代表它本身就是一个已经注册的路由。比如用户如果访问/api，但是没有对应的路由接口，就会返回404notfound
router = APIRouter(prefix='/user', tags=['用户信息接口'])


@router.get('/me')
def get_user_info(current_user: User = Depends(get_current_user)):
    """
    获取当前登录用户的信息
    :param current_user:
    :return:
    """
    return Response.success(data=user_service.get_user_info(current_user))


@router.put("/me")  # PUT 请求通常用于完整更新某个指定资源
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

    # 给这个接口声明依赖，处理请求时先执行 get_current_admin。依赖函数正常返回，没有抛出异常，就算通过。


@router.get("/list", dependencies=[Depends(get_current_admin)])
def get_user_list(
        page: int = Query(1, ge=1),
        page_size: int = Query(10, ge=1, le=100),
        keywords: str | None = None,
        db: Session = Depends(get_db),
):
    res = user_service.get_user_page_list(db, page, page_size, keywords)
    return Response.success(data=res)


@router.post("", dependencies=[Depends(get_current_admin)])
def create_user(data: UserCreateRequest,
                db: Session = Depends(get_db)
                ):
    res = user_service.create_user(db, data)
    return Response.success(data=res)


# {user_id} 表示路径参数，这部分路径的值会被提取出来，传给函数中的同名参数。
@router.put("/{user_id}", dependencies=[Depends(get_current_admin)])
def update_user(data: UserUpdateRequest,
                user_id: int,
                db: Session = Depends(get_db)
                ):
    res = user_service.update_user(db, user_id, data)
    return Response.success(data=res)

@router.delete("/{user_id}")
def delete_user(
        user_id: int,
        current_user: User = Depends(get_current_admin),
        db: Session = Depends(get_db)
):
    user_service.delete_user(db, user_id, current_user)
    return Response.success(message='删除成功')
