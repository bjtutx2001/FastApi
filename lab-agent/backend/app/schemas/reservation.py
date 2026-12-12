from pydantic import BaseModel, ConfigDict, computed_field


class ReservationCreateRequest(BaseModel):
    lab_id: int
    equipment_id: int | None = None
    date: str
    start_time: str
    end_time: str
    remark: str | None = None


class ReservationResponse(BaseModel):
    id: int
    user_id: int
    user_name: str | None = None
    lab_id: int
    lab_name: str | None = None
    equipment_id: int | None = None
    equipment_name: str | None = None
    status: int
    date: str
    start_time: str
    end_time: str
    remark: str | None = None

    #允许使用model_validate从对象获取属性，并且对象属性必须包含所有模型的必填属性
    model_config = ConfigDict(from_attributes=True)

    @computed_field     #这是 Pydantic 提供的装饰器，用于声明计算字段。
    @property           #这是 Python 内置的装饰器，可以让你像访问普通属性一样访问方法的返回值。这里A.type就会得到执行type函数的返回值
    def type(self) -> str:
        return "设备" if self.equipment_id is not None else "实验室"

class AuditReservationRequest(BaseModel):
    status: int  #1/2
