from typing import TypedDict
from langgraph.graph import END,START,StateGraph

#定义状态State，可以将它理解为整个工作流的公共数据容器。
class State(TypedDict):
    question: str
    answer: str

#定义一个节点,节点的输入必须是State
def greet(state: State) -> State:
    return  {
        'question': state['question'],
        'answer': state['answer']+'图已运行',
    }       #LangGraph 的节点不需要返回完整的 State，只需要返回需要更新的字段。 没有返回的字段会保留原来的值。

#创建图
builder = StateGraph(State)         #图构建器，传入 State 的作用是告诉 LangGraph，当前图使用什么样的状态结构。
builder.add_node('greet',greet)                        #注册节点，'greet'是节点在图中的名称，greet是节点实际执行的函数
                                                       #START是内置特殊标记，表示图的入口，表示图开始后，运行'greet'节点
builder.add_edge(START,'greet')                #表示 greet 节点执行完成后，结束图的运行。
graph=builder.compile()                                #编译图

result = graph.invoke({
    'question':'你好',
    'answer':''
})

print(result)