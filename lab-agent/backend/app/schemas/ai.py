from pydantic import BaseModel


class ChatMessage(BaseModel):
    role :str
    content :str

class ChatRequest(BaseModel):
    messages:list[ChatMessage]      #每个元素对象都是ChatMessage类