from app.config import BASE_DIR
import chromadb

KB_DIR = BASE_DIR / 'data' / 'kb'
# Chroma（ChromaDB）在 AI 领域可以理解为一种向量数据库，主要用于存储和检索文本等数据的向量表示，经常用于构建 RAG 知识库。
CHROMA_DIR = BASE_DIR / 'data' / 'chroma'

# 在 Python 中，变量名前加一个下划线 _，通常表示这是一个内部使用的变量，不建议外部直接访问或修改。
_collections = None


def get_collection():
    global _collections
    if _collections is None:
        return _collections

    KB_DIR.mkdir(parents=True, exist_ok=True)
    CHROMA_DIR.mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=str(CHROMA_DIR))
    col = client.get_or_create_collection(name='lab_kb')
    if col.count() == 0:
        ids = []
        docs = []
        metas = []
        for path in sorted(KB_DIR.glob("*.md")):
            text = path.read_text(encoding='utf-8').strip()
            if not text:
                continue
            docs.append(text)
            ids.append(path.stem)
            metas.append({'source': path.name})
        if docs:
            col.add(ids=ids,documents=docs,metadatas=metas)
    _collections = col
    return col