from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app.common.exceptions import BusinessException
from app.database import get_db
from app.models.user import User
from app.utils.jwt import decode_access_token

# 创建一个用于从 HTTP 请求头中提取 Bearer Token 的身份认证依赖对象。
# 这里tokenUrl 的作用是为接口文档（FastAPI 可以根据你的 Python 代码自动生成接口文档。）补充认证相关的说明，而不是参与后端实际的 Token 提取逻辑。
# OAuth2PasswordBearer 这个类同时承担了两个独立的功能。1、后端处理请求，2、配置接口文档（需要tokenurl）
# OAuth2PasswordBearer 声明的是 OAuth2 密码认证模式，所以 Authorize 界面会提供用户名和密码输入框。而tokenurl是指定由Authorize  获取到的数据发送给谁
# Token 保存在 Swagger UI 客户端中，而不是后端的 oauth2_scheme 对象中。
# oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")
bearer_scheme = HTTPBearer()


# jwt 鉴权，判断用户是否合法/过期
# 让 FastAPI 在执行接口函数之前，调用这个工具，从当前 HTTP 请求中提取 Token。
def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
                     db: Session = Depends(get_db)) -> User:
    """
    JWT鉴权验证
    :param token:
    :param db:
    :return: 用户
    """
    token = credentials.credentials
    try:
        # 解析token，返回字典
        payload = decode_access_token(token)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="登录已失效，请重新登录"
        )
    # 字典get方法
    user_id = payload.get('user_id')
    if not user_id:
        # raise 是 Python中的一个关键字，作用是主动抛出异常，中断当前正常的代码执行流程。后面可以跟异常类或者异常实例对象。
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="无效的登录凭证"
        )
    # 从数据库根据用户id查询用户信息
    user = db.query(User).filter(User.id == user_id).first()
    # Token 有效不代表账号仍存在，查不到用户时拒绝本次访问。
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户不存在，请重新登录",
        )
    if user.status != 1:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户被禁用"
        )
    return user


def get_current_admin(current_user: User = Depends(get_current_user)):
    """
    管理员鉴权,依赖get_current_user
    :param current_user:
    :return:
    """
    if current_user.role != 'admin':
        raise BusinessException(
            message='无权限访问',
            code = 403
        )
    return current_user
