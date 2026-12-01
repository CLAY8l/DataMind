
from langchain_ollama import ChatOllama
from app.config import settings


class OllamaClient:

    def __init__(self):
        self.llm = ChatOllama(
            model=settings.ollama_model,
            base_url=settings.ollama_base_url,
            temperature=0,
            num_ctx=8192,        # was 4096: prompt (~1.5k) + output must fit
            num_predict=2048,    # was 1536
            reasoning=False,     # replaces think=False; disables Qwen thinking
        )

    def generate(self, prompt: str) -> str:
        response = self.llm.invoke(prompt)
        
        if not response.content:
            raise ValueError(
                "Ollama returned empty content. Check the model response."
            )

        return response.content
