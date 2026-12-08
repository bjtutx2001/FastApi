import bcrypt
#这个库提供了对用户密码进行安全哈希处理，以及验证用户输入的密码是否正确等方法

def hash_password(password: str) -> str:
    """
    对密码进行加密
    :param password:
    :return:
    """
    return bcrypt.hashpw(
        password.encode("utf-8"),
        bcrypt.gensalt()        #生成一个随机盐（Salt）。
    ).decode("utf-8")

def verify_password(password: str, hashed_password: str) -> bool:
    """
    验证密码是否匹配
    :param password: 前端获取的密码
    :param hashed_password: 数据库里的密码（经过了hash加密的），数据库通常不存储明文密码
    :return:
    """
    return bcrypt.checkpw(password.encode("utf-8"), hashed_password.encode("utf-8"))