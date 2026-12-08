from pydantic_settings import BaseSettings, SettingsConfigDict  # Pydantic：让数据定义和校验更加严谨、简洁。
from pathlib import Path

# resolve()是path对象方法表示将路径转换为绝对路径，并解析其中的 ..（返回上一级目录）、符号链接等。
BASE_DIR = Path(__file__).resolve().parent.parent  # 后端项目的根路径


class Settings(BaseSettings):
    DATABASE_URL: str
    JWT_SECRET_KEY: str
    JWT_EXPIRE_HOURS: int = 24
    JWT_ALGORITHM: str = "HS256"

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env", env_file_encoding="utf-8"
    )


# 看上去没有交换，但是还是能读取配置信息，因为：
# DATABASE_URL: str 并没有主动读取 .env，它只是声明了一个需要被赋值的字段。真正负责读取和匹配的是 BaseSettings 在实例化过程中实现的机制。
"""
pydantic_settings配置来源优先级：
1、初始化参数（Settings(...)）
2、操作系统环境变量
3、.env 文件
4、文件机密（Secrets）
5、默认字段值
"""

settings = Settings()
# print(Settings.model_fields)
# print(Settings.model_config)
#
# print(settings.DATABASE_URL)

UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
MAX_FILE_SIZE = 100 * 1024 * 1024
ALLOWED_EXTENSIONS = {
    ".jpg",
    ".jpeg",
    ".png",
    ".gif",
    ".webp",
    ".pdf",
    ".doc",
    ".docx",
    ".xls",
    ".xlsx",
    ".zip",
}
