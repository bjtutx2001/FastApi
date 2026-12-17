"""

"""
import json
from langgraph.graph import END, START, StateGraph
from typing import TypedDict

class State(TypedDict,total=False):
    jd:str
    direction:str
    result:str
                                        #LangGraph 在节点函数执行结束之后，会自动将节点返回的数据合并到当前 State 中。
def extract(state:State)->State:        #这里就是一个正常的函数，返回的也只是一个字典，如果不在图里使用，就在正常程序使用，只会返回一个字典
    """判断岗位方向"""
    text = state['jd'].lower()

    if '前端' in text:
        direction = '前端'
    if 'python' in text:
        direction = '后端'
    else:
        direction = '其他'

    return {'direction':direction}

def report(state:State)->State:
    direction = state['direction']
    return  {'result':f'分析完成，岗位方向：{direction}'}

builder = StateGraph(State)
#注册节点
builder.add_node('extract',extract)
builder.add_node('report',report)
#边链接。顺序编排，从START一直到END
builder.add_edge(START,'extract')
builder.add_edge('extract','report')
builder.add_edge('report',END)

graph = builder.compile()

def main():
    inital_state:State = {
        'jd':'招聘Python后端工程师'
    }
    print(f'初始输入：+{json.dumps(inital_state,ensure_ascii=False,indent=4)}')       #将 Python 对象转换为 JSON 格式的字符串，并保留中文等非 ASCII 字符的原始显示形式。
    #stream() 采用流式执行的方式，可以在图运行过程中不断获取中间节点的结果。
    # for update in graph.stream(inital_state,stream_mode='updates'):       #stream_mode='updates'，指定流式输出的数据类型，每个节点返回的状态更新State
    #     print(json.dumps(update,ensure_ascii=False,indent=4))         #每次获取的 update 都是一个字典。{"节点名称": {"节点返回的状态更新字段": 更新值}}
    #直接运行到最后一步                                                         #stream_mode='values',输出State的完整内容
    result = graph.invoke(inital_state)     #invoke() 会等待整个图执行完成，然后返回最终的 State。
    print(result)

if __name__ == '__main__':
    main()