from sqlalchemy import ForeignKey, String, Integer
from sqlalchemy.orm import Mapped, relationship, mapped_column

from app.database import Base
from app.models.lab import Lab


class Equipment(Base):
    __tablename__ = "equipment"
    __table_args__ = {"comment": "实验室设备表"}

    lab_id: Mapped[int] = mapped_column(ForeignKey("labs.id"), comment='所属实验室', nullable=False)
    name: Mapped[str] = mapped_column(String(50), comment="设备名称", nullable=False)
    description: Mapped[str | None] = mapped_column(String(500), comment="设备说明")
    img: Mapped[str | None] = mapped_column(String(200), comment="图片",)
    spec: Mapped[str | None] = mapped_column(String(100), comment="型号规格")
    quantity: Mapped[int] = mapped_column(Integer, comment="数量", default=1)
    status: Mapped[int] = mapped_column(default=1, comment="状态：0-维修，1-正常")

    #关联属性名：Mapped[返回的对象类型 Lab]
    lab: Mapped[Lab] = relationship()
