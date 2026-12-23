from typing import Any
from langchain_core.runnables import RunnableConfig
from sqlalchemy.orm import Session
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage, ToolMessage
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition
from app.common.exceptions import BusinessException
from app.models.user import User
from app.schemas.ai import ChatRequest
from app.services import agent_tools
from app.config import settings
from app.services.get_model import get_client
import logging

logger = logging.getLogger(__name__)

#系统提示词一定要写清楚。这样agent的执行才稳健

# 工具英文名 → 页面上给人看的中文过程文案
TOOL_LABELS = {
    "search_lab_docs": "检索实验室知识库",
    "list_open_labs": "查询开放实验室",
    "list_lab_equipments": "查询实验室设备",
    "create_lab_reservation": "提交预约",
    "get_today": "获取今天日期",
}

def _build_history(data:ChatRequest)->list:     #函数名前加一个下划线 _，表示这个函数是内部使用的函数（约定俗成的私有函数）。函数主要供当前模块内部使用，不建议其他模块直接调用。
    """封装历史消息"""
    history = []
    for message in data.messages:
        if message.role == "user" and message.content.strip():
            history.append(HumanMessage(content=message.content.strip()))
        elif message.role == "assistant" and message.content.strip():
            history.append(AIMessage(content=message.content.strip()))
    if not history:
        raise BusinessException(message="请输入您要对话的内容")
    return history

def build_agent(db: Session, current_user: User):
    tools = agent_tools.build_tools(db, current_user)   #创建工具
    model=get_client()  #初始化模型
    model_with_tools = model.bind_tools(tools)  #绑定工具
    def agent_node(state: MessagesState):
        """langGraph 执行的工作流 的节点"""
        response = model_with_tools.invoke(state["messages"])
        return {"messages": [response]}     #节点返回的内容必须是state字典，可以只返回部分键值对，表示更新状态，langgraph框架会自动根据返回内容更新state

    graph = StateGraph(MessagesState)   #指定agent状态结构
    graph.add_node("agent", agent_node)  # 调用大模型的节点
    # ToolNode是LangGraph内置的一个专门负责执行工具的节点类，可以自动解析大模型返回的工具调用请求，执行对应的工具，并将执行结果封装成ToolMessage。
    graph.add_node("tools", ToolNode(tools))  # tool call的节点
    graph.add_edge(START, "agent")  # 流程的起点，call LLM
    graph.add_conditional_edges(
        "agent", tools_condition    #使用tools_condition,工具节点需要命名为 "tools"，因为 tools_condition 返回的是 "tools"。如果想自定义节点名称，也可以通过映射指定。
    )  #tools_condition 是 LangGraph 内置的一个条件路由函数，用于判断大模型是否发出了工具调用请求，有的话就根据返回的tools跳转到toolnode节点，没有就返回__end__
    graph.add_edge("tools", "agent")  # 让agent看tool调用的结果
    # compile()是LangGraph中StateGraph类的一个编译方法，作用是将已经定义好的图结构转换成一个可以实际运行的工作流对象。
    return graph.compile()

def _tool_output_preview(output: Any, limit: int = 200) -> str:
    """把工具结果收成短预览，避免整段 JSON 刷到前端过程区。"""
    # LangGraph 里工具结果经常是 ToolMessage，正文在 .content
    if isinstance(output, ToolMessage):
        output = output.content
    text = output if isinstance(output, str) else str(output)
    # 太长就截断，末尾加省略号
    return text if len(text) <= limit else text[:limit] + "…"

def _chunk_text(chunk: Any) -> str:
    """从模型流式 chunk 里抠出纯文本。
    content 有时是 str，有时是 [{type, text}, ...] 这种块列表，要统一成字符串。
    """
    if chunk is None:
        return ""
    # chunk 可能是 AIMessageChunk，真正字在 .content
    content = getattr(chunk, "content", None)       #getattr() 主要是一种防御性编程的写法，万一chunk不是AIMessage，没有content就报错了
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for part in content:
            if isinstance(part, dict):
                parts.append(part.get("text") or "")
            elif isinstance(part, str):
                parts.append(part)
        return "".join(parts)
    return str(content) if content is not None else ""

def run_agent(db: Session, current_user: User, data: ChatRequest):
    """大模型对话"""
    if not data.messages:
        raise BusinessException(message="对话内容为空")
    history = _build_history(data)

    agent = build_agent(db, current_user)
    try:
        result = agent.invoke(
            {"messages": [SystemMessage(content=settings.SYSTEM_PROMPT), *history]},
            config={"recursion_limit": 10},
        )  # 图执行步数上限（agent、tools 每执行一次各算一步）
    except BusinessException:
        raise       #当前捕获到的异常原样重新抛出，继续交给上层处理。
    except Exception:
        raise BusinessException(message="大模型调用失败，请稍后重试")

    messages = result.get("messages") or []
    if not messages:
        raise BusinessException(message="大模型没有任何返回内容")
    for message in reversed(messages):
        if isinstance(message, AIMessage) and message.text.strip():
            content = message.text.strip()
            """
            message的content属性可能有多个列表或字符串，包含多模态消息，message.text方法会自动拼接文本消息
            content=[
            "你好，",
            {"type": "text", "text": "我是"},         这里type=text表示文本内容
            "一个",
            {"type": "text", "text": "实验室助手。"},
            {"type": "image", "url": "https://example.com/image.png"}
            ]
            """
            if content:
                return content      #一旦执行到 return，整个函数就会立即结束，后续的循环也不会继续执行。因此只返回最后一条AImessage

    """
    可以这样写，直接检查最后一条消息，避免误返回历史回答。
    message = messages[-1] if messages else None

        if isinstance(message, AIMessage) and not message.tool_calls:
            content = message.text.strip()
            if content:
                return content

    raise BusinessException(message="大模型未返回有效回答")
    """

async def stream_agent(db: Session, current_user: User, data: ChatRequest):
    """
    生成器：边跑 Agent 边 yield 事件，供 SSE 推给前端。
    事件类型：status / tool_start / tool_end / token / done / error
    """
    try:
        history = _build_history(data)
        agent = build_agent(db, current_user)
        inputs = {'messages': [SystemMessage(content=settings.SYSTEM_PROMPT), *history]}
        # yield 先交出这一条，生成器暂停，调用方再次取值时继续执行
        yield {'type':'status','message':'正在思考......'}

        # astream_events：图每走一步（调工具、吐字）都会冒出一个内部事件
        config: RunnableConfig = {
            "recursion_limit": 10
        }
        async for event in agent.astream_events(
                inputs,
                version='v2',
                config=config,  # 图执行步数上限，防 agent⇄tools 空转
        ):
            """
            事件的基本结构：
            {
                "event": str,
                "name": str,        产生当前事件的组件运行名称
                "run_id": str,
                "parent_ids": list,
                "tags": list,
                "metadata": dict,   描述事件产生时的运行环境、组件信息、所属节点等。
                "data": dict        存储当前事件实际产生的输入、输出或消息块。
            }
            data的基本结构：
            "data": {
                "output": ToolMessage(          这里data的主要字段是input，chunk还是output取决于事件类型是start，stream还是end
                    content='{"lab_id": 1, "设备": ["显微镜", "离心机", "电子天平"]}',
                    name="list_lab_equipments",         产生这条工具消息的工具名称
                    tool_call_id="call_1"               本次工具调用的唯一标识
                )
            }
            """
            kind = event.get("event")
            if kind == "on_tool_start":
                name = event.get("name") or ""
                yield {
                    "type": "tool_start",
                    "name": name,
                    "label": TOOL_LABELS.get(name, name),  # 没有中文映射就退回英文名
                }
            elif kind == "on_tool_end":
                name = event.get("name") or ""
                yield {
                    "type": "tool_end",
                    "name": name,
                    "label": TOOL_LABELS.get(name, name),
                    # 只给预览；完整结果仍在图内部 messages 里给模型用
                    "preview": _tool_output_preview(
                        (event.get("data") or {}).get("output")
                    ),
                }
            elif kind == "on_chat_model_stream":
                # 只收 agent 节点的字；其它内部节点的噪声丢掉
                meta = event.get("metadata") or {}
                if meta.get("langgraph_node") not in (None, "agent"):
                    continue
                text = event["data"]["chunk"].text
                if text:     #不要strip(),因为流式输出过程中，单个 chunk 可能只有一个空格或者换行符，这些也是正文的一部分，过滤掉可能导致 Markdown 格式错乱。
                    yield {"type": "token", "content": text}
        yield {"type": "done"}
    except BusinessException as e:
        yield {'type':'error','message':e.message}
    # except BusinessException as e:
    #     raise     #捕获异常后重新抛出，就会执行自定义的异常处理函数
    except Exception:
        logger.exception("Agent 流式调用失败")
        yield {'type':'error','message':"大模型调用失败，请稍后重试"}
