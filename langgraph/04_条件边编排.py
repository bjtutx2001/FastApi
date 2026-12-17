import json
from langgraph.graph import END, START, StateGraph
from typing import TypedDict

class State(TypedDict,total=False):
    jd:str
    direction:str
    result:str

def extract(state:State)->State:
    """判断岗位方向"""
    text = state['jd'].lower()

    if '前端' in text:
        direction = '前端'
    elif 'python' in text:
        direction = '后端'
    else:
        direction = '其他'

    return {'direction':direction}

def fronted_report(state:State)->State:
    direction = state['direction']
    return {'result':f'岗位方向:{direction}，重点关注页面构建'}

def backed_report(state:State)->State:
    direction = state['direction']
    return {'result':f'岗位方向:{direction}，重点关注接口设计'}

def other_report(state:State)->State:
    return {'result':'未识别到岗位方向'}

def router_direction(state:State)->str:
    return state['direction']

builder = StateGraph(State)
#注册节点
builder.add_node('extract',extract)
builder.add_node('fronted_report',fronted_report)
builder.add_node('backed_report',backed_report)
builder.add_node('other_report',other_report)

builder.add_edge(START,'extract')
builder.add_conditional_edges(
    'extract',      #执行完后需要进行条件判断的节点
    router_direction,       #判断的函数，路径选择依据
    {'前端':'fronted_report','后端':'backed_report','其他':'other_report'},   #根据路由函数的返回找对应节点
)
builder.add_edge('fronted_report',END)
builder.add_edge('backed_report',END)
builder.add_edge('other_report',END)

graph = builder.compile()
graph.get_graph().draw_mermaid_png(
    output_file_path="./data/graph.png"
)
def main():
    inital_state: State = {
        'jd': '前端'
    }
    print(
        f'初始输入：+{json.dumps(inital_state, ensure_ascii=False, indent=4)}')

    # result = graph.invoke(inital_state)
    # print(result)

    for update in graph.stream(inital_state,stream_mode='values'):
        print(update)


if __name__ == '__main__':
    main()
