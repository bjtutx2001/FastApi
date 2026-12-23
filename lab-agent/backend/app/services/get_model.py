from langchain.chat_models import init_chat_model
from app.common.exceptions import BusinessException
from app.config import settings


def get_client():
    if not settings.OPENAI_API_KEY:
        raise BusinessException(message='未获取到API_KEY')
    return init_chat_model(
        model = settings.MODEL,
        api_key = settings.OPENAI_API_KEY,
        base_url = settings.OPENAI_API_BASE,
    )