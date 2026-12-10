from sqlalchemy import String, Integer
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Lab(Base):

    __tablename__ = "labs"
    __table_args__ = {'comment':'实验室信息表'}

    lab_name:Mapped[str] = mapped_column(String(50),comment='实验室名称',nullable=False)
    location:Mapped[str | None] = mapped_column(String(100),comment='实验室位置')
    capacity:Mapped[int] = mapped_column(Integer,comment='实验室容纳人数',default=0)
    open_time:Mapped[str | None] = mapped_column(String(20),comment='开放开始时间')
    close_time: Mapped[str | None] = mapped_column(String(20), comment="开放结束时间")
    description: Mapped[str | None] = mapped_column(String(500), comment="简介")
    img: Mapped[str | None] = mapped_column(String(200), comment="封面图")
    # 常见类型都可以根据Mapped[...]自动推断，因此可以省略。如果需要指定长度、精度或具体数据库类型，就要显式写,比如String(50)
    status: Mapped[int] = mapped_column(default=1, comment="状态：0-关闭，1-开放")

