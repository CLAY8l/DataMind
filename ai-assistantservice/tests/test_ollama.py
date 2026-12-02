
from app.llm.ollama_client import OllamaClient


def main():

    # Initialize Ollama
    ollama = OllamaClient()

    # Send a prompt
    prompt = """
    You are an AI assistant for DataMind.

    Explain briefly what a KPI is
    and give three examples of e-commerce KPIs.
    """

    # Get the model response
    response = ollama.generate(prompt)

    print("\nDataMind AI Response:")
    print(response)


if __name__ == "__main__":
    main()
