import json
import logging
from typing import Any

from langchain.chat_models import init_chat_model
from langchain_core.messages import ToolMessage
from sqlalchemy.orm import Session
from app.common.exceptions import BusinessException
from app.config import settings
from app.schemas.ai import ChatRequest
from app.services import kb_service, lab_service, equipment_service

logger = logging.getLogger(__name__)


def get_client():
    if not settings.OPENAI_API_KEY:
        raise BusinessException(message='未获取到API_KEY')
    return init_chat_model(
        model = settings.MODEL,
        api_key = settings.OPENAI_API_KEY,
        base_url = settings.OPENAI_API_BASE,
    )

TOOLS = [
    {
        'type':'function',          #工具类型
        'function':{                #函数的详细信息
            'name':'list_open_labs',    #工具名称
            'description':'查询当前开放中的实验室列表，可以按照名称关键字来筛选',     #工具功能
            'parameters':{      #函数的参数定义
                'type':'object',        #参数整体是一个对象
                'properties':{          #具体有哪些参数
                    'keywords':{'type':'string','description':'实验室的名称关键字，可以为空'},
                }
            }
        }
    },
    {
        'type':'function',
        'function':{
            'name':'list_lab_equipments',
            'description':'查询某个实验室下的设备列表',
            'parameters':{
                'type':'object',
                'properties':{
                    "lab_id": {"type": "integer","description": "实验室 ID",},
                    "keywords": {"type": "string","description": "设备名称的关键字，可以为空",}
                },
                'required': ['lab_id']      #必传参数，属于parameters
            }
        }
    },
]

def run_tool(db: Session, name: str, arguments: dict[str,Any]) -> str:
    # try:                                            #argments是大模型返回的信息。通常是一个json格式的字符串
    #     args = json.loads(arguments or "{}")        #将 JSON 格式的字符串转换为 Python的字典对象。这个过程也叫做反序列化（Deserialization）。
    # except json.JSONDecodeError:
    #     return json.dumps({"error": "参数不是合法的json"}, ensure_ascii=False)     #dump可以理解为存储、导出

    try:
        if name == "list_open_labs":
            keywords = (arguments.get("keywords") or "").strip() or None
            page = lab_service.get_lab_page_list(
                db, page=1, page_size=10, keywords=keywords, status=1
            )
            rows = [
                {
                    "id": item.id,
                    "name": item.lab_name,
                    "location": item.location,
                    "capacity": item.capacity,
                    "open_time": item.open_time,
                    "close_time": item.close_time,
                }
                for item in page.list
            ]
            return json.dumps({"total": page.total, "labs": rows}, ensure_ascii=False)

        elif name == "list_lab_equipments":
            lab_id = arguments.get("lab_id")
            if not lab_id:      #not A表示A没有内容，包括None，空字符串''(没有内容，有空格也不叫空字符串)、集合、列表等等，A is None严格要求A等于None
                return json.dumps(
                    {'error':'参数缺少实验室lab_id'},ensure_ascii=False
                )
            keywords = (arguments.get("keywords") or "").strip() or None
            page = equipment_service.get_equipment_page_list(
                db, page=1, page_size=10, keywords=keywords,lab_id=lab_id      #大模型返回的json中的值可能是字符串
            )
            rows = [
                {
                    "id": item.id,
                    "name": item.name,
                    "lab_id":item.lab_id,
                    "lab_name": item.lab_name,
                    "spec": item.spec,
                    "quantity": item.quantity,
                    "status": item.status,
                }
                for item in page.list
            ]
            return json.dumps({"total": page.total, "equipments": rows}, ensure_ascii=False)
        else:
            return json.dumps({"error": f"未找到工具：{name}"}, ensure_ascii=False)

    except Exception as exc:
        return json.dumps({"error": str(exc)}, ensure_ascii=False)


def chat(db:Session,data:ChatRequest):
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
    model = get_client()
    #绑定工具的本质，就是让大模型知道有哪些工具可以使用，以及如何生成调用参数。因此传入多种参数
    #当传入@tool装饰器装饰的工具时，langchain会自动提取工具名字、描述和参数结构；传入普通函数时根据函数签名和文档字符串生成工具描述；
    #传入Pydantic 模型类根据模型字段生成工具描述；这里传入的是OpenAI 格式的工具字典，直接使用已有的工具描述
    model_with_tools = model.bind_tools(tools=TOOLS,tool_choice='auto')
    try:
        for _ in range(3):
            #调用大模型
            response=model_with_tools.invoke(history)
            #获取工具调用请求
            tool_calls = response.tool_calls
            if not tool_calls:  #没有工具调用，直接返回大模型输出
                if not response.text.strip():
                    raise BusinessException(message='大模型没有返回内容')
                return response.text
            history.append(response)
            for call in tool_calls:
                """
                tool_calls的结构是这样的：
                response.tool_calls = [
                    {
                        "name": "list_lab_equipments",
                        "args": {
                            "lab_id": 1,
                            "keywords": "显微镜"
                        },
                        "id": "call_abc123",
                        "type": "tool_call"
                    },
                    {
                        "name": "list_labs",
                        "args": {},
                        "id": "call_def456",
                        "type": "tool_call"
                    }
                ]
                """
                result = run_tool(db, call['name'], call['args'])
                """
                ToolMessage的数据结构
                ToolMessage(
                    content='{"lab_id": 1, "equipments": ["显微镜", "离心机"]}',
                    tool_call_id="call_abc123",
                    name="list_lab_equipments"
                )
                """
                history.append(
                    ToolMessage(
                        content=result,
                        tool_call_id=call['id'],
                        name=call['name'],
                    )
                )
        res = model.invoke(history)
        if not res.text.strip():
            raise BusinessException(message='大模型没有返回内容')
        return res.text

    except BusinessException:       #第一个 except 的作用是捕获业务异常，并将原来的异常原样重新抛出，保留原来的错误提示。
        raise
    except Exception as e:
        raise BusinessException(message='大模型调用失败，请稍后重试') from e     #from e可以省略



"""
绑定工具后，LLM 会根据工具描述、参数定义、用户问题以及历史消息，自主判断：
1. 是否需要调用工具。
2. 需要调用哪个工具。
3. 需要传入哪些参数。
4. 各个参数应该取什么值。
对于多个工具的调用，参数不一定直接来自用户问题可以来自于工具调用的返回结果：
比如用户先问"帮我查询物理实验室的显微镜"，大模型可能会先调用查询实验室列表的工具，然后返回：
{
    "name": "list_labs",
    "args": {},
    "id": "call_001",
    "type": "tool_call"
}
工具根据args执行，并返回
[
    {"id": 1, "name": "化学实验室"},
    {"id": 2, "name": "物理实验室"}
]
大模型下一次调用，就可以根据工具执行结果调用第二个工具，此时已经有了第二个参数id
{
    "name": "list_lab_equipments",
    "args": {
        "lab_id": 2,
        "keywords": "显微镜"
    },
    "id": "call_002",
    "type": "tool_call"
}

因此，工具调用本质上仍然是大模型根据上下文进行 Token 预测和生成的过程，只不过生成的是结构化的工具调用信息。
"""
