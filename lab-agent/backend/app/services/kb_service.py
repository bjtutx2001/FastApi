from app.common.exceptions import BusinessException
from app.config import BASE_DIR, settings
import chromadb
from chromadb.api.models.Collection import Collection
from chromadb.utils.embedding_functions import (
    ChromaLangchainEmbeddingFunction
)
from app.services.embedding_service import QwenEmbeddingFunction

KB_DIR = BASE_DIR / 'data' / 'kb'
# Chroma（ChromaDB）在 AI 领域可以理解为一种向量数据库，主要用于存储和检索文本等数据的向量表示，经常用于构建 RAG 知识库。
CHROMA_DIR = BASE_DIR / 'data' / 'chroma'

# 在 Python 中，变量名前加一个下划线 _，通常表示这是一个内部使用的变量，不建议外部直接访问或修改。
_collections = None

class LabEmbeddingFunction(ChromaLangchainEmbeddingFunction):
    def embed_query(self, input: list[str]) -> list[list[float]]:
        # Chroma 1.5.9 按批传入 input，LangChain 每次接收一个问题。
        return [self.embedding_function.embed_query(text) for text in input]


def get_collection() -> Collection:
    global _collections
    if _collections is not None:
        return _collections

    KB_DIR.mkdir(parents=True, exist_ok=True)
    CHROMA_DIR.mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=str(CHROMA_DIR))        #传入的是str
    embedding_function = QwenEmbeddingFunction()

    #创建或获取 ChromaDB 中的一个 Collection，如果该集合没有数据，就读取指定目录下的所有 Markdown 文件，将它们添加到向量数据库中，最后返回该集合。
    col = client.get_or_create_collection(name='lab_kb',embedding_function=embedding_function)
    if col.count() == 0:
        ids = []
        docs = []
        metas = []
        #sort会遍历传入的可迭代对象，将其中的元素取出并排序，默认升序，最终返回新的列表
        for path in sorted(KB_DIR.glob("*.md")):    #glob() 用于按照指定模式查找文件，*表示匹配任意长度字符，.md表示后缀必须是.md
            text = path.read_text(encoding='utf-8').strip()
            if not text:
                continue
            docs.append(text)
            ids.append(path.stem)       #路径最后一个对象去掉后缀的文件名
            metas.append({'source': path.name})
        if docs:     #列表不为空就添加
            col.add(ids=ids,documents=docs,metadatas=metas)
    _collections = col
    return col

def search(query: str):
    """根据关键字检索向量库"""
    col = get_collection()
    if col.count() == 0:
        return ""
    limit = min(5, col.count())
    res = col.query(query_texts=[query], n_results=limit)
    docs = (res.get("documents") or [[]])[0]        #结果是双层列表，因为支持一次查询多条数据
    metas = (res.get("metadatas") or [[]])[0]       #使用[[]]而不是[]是因为后面还要进行索引操作，[]用[0]会报错
    distances = (res.get("distances") or [[]])[0]

    parts = []
    for doc,meta,dist in zip(docs,metas,distances):  #zip()用于将多个可迭代对象中相同位置的元素进行一一配对，组成元组。
        # 0-1 越接近1表示越相关
        score = 1 / (1 + dist)
        if score < 0.5:
            continue    #相关度很低，过滤掉
        name = (meta or {}).get('source') or ''
        parts.append({"score": score, "content": f"[{name}]\n{doc}"})
    print(f"检索出来的结果以及相关性分数：{parts}")
    parts.sort(key=lambda x: x["score"], reverse=True)      #sort直接修改原列表，sorted返回修改后的对象
    #lambda x: x["score"]等价于def get_score(x): return x["score"]
    final_parts = [item["content"] for item in parts[:2]]
    return '\n\n'.join(final_parts)
