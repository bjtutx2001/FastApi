import logging
from langchain.chat_models import init_chat_model
from app.common.exceptions import BusinessException
from app.config import settings
from app.schemas.ai import ChatRequest
from app.services import kb_service

logger = logging.getLogger(__name__)


def get_client():
    if not settings.OPENAI_API_KEY:
        raise BusinessException(message='未获取到API_KEY')
    return init_chat_model(
        model = settings.MODEL,
        api_key = settings.OPENAI_API_KEY,
        base_url = settings.OPENAI_API_BASE,
    )


def chat(data:ChatRequest):
    """大模型对话"""
    if not data.messages:
        raise BusinessException(message='对话内容为空')
    history = []
    for message in data.messages:
        if message.role in ('user','assistant') and message.content.strip():
            # history.append({'role': message.role, 'content': message.content})
            history.append(message.model_dump())        #model_dump会把pydantic模型对象转成字典
    if not history:
        raise BusinessException(message='请输入您要对话的内容')

    question = next(
        #生成器表达式，使用reversed不会改变原迭代器，而是返回一个反向迭代器
        (item['content'] for item in reversed(history) if item["role"] == "user"), ""
    )
    knowledge = ""
    if question:
        try:
            knowledge = kb_service.search(query=question)
        except Exception:
            logger.exception("知识库检索失败，本次使用普通对话")
    system_prompt = settings.SYSTEM_PROMPT
    if knowledge:
        system_prompt += '\n\n以下是检索到的实验室的资料：\n' + knowledge        #拼接系统提示词

    #往历史记录加入系统提示词
    history=[
        {'role':'system','content':system_prompt},
        *history,
    ]
    try:
        model = get_client()
        # 传给大模型历史消息，是为了让它理解上下文；大模型返回的则是根据这些上下文生成的新消息。langchain封装的回复只包含本次回复信息，是一个AImessage对象
        response=model.invoke(history)
    except BusinessException:       #第一个 except 的作用是捕获业务异常，并将原来的异常原样重新抛出，保留原来的错误提示。
        raise
    except Exception as e:
        raise BusinessException(message='大模型调用失败，请稍后重试') from e
    if not response:        #判断大模型是否有响应
        raise BusinessException(message='大模型没有返回响应')
    res = response.content  #判断响应是否为空
    if not res or not res.strip():
        raise BusinessException(message='大模型没有返回内容')
    return res
