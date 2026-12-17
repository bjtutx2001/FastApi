from openai import OpenAI
from chromadb import EmbeddingFunction, Documents, Embeddings
from app.config import settings


class QwenEmbeddingFunction(EmbeddingFunction[Documents]):

    def __init__(self):
        self.client = OpenAI(
            api_key=settings.OPENAI_API_KEY,
            base_url=settings.OPENAI_API_BASE,
            timeout=8,
            max_retries=0
        )

        self.model = settings.EMBED_MODEL.removeprefix("openai:")

    def __call__(self, input: Documents) -> Embeddings:
        """将文本列表转换为向量列表"""

        response = self.client.embeddings.create(
            model=self.model,
            input=input
        )

        return [item.embedding for item in response.data]

    @staticmethod
    def name() -> str:
        return "qwen_embedding"

    def get_config(self) -> dict:
        return {"model": self.model}

    @staticmethod
    def build_from_config(config: dict):
        instance = QwenEmbeddingFunction()
        instance.model = config["model"]
        return instance