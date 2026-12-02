
from app.services.dataset_chat_service import DatasetChatService
from app.tools.analytics.langchain_tools import create_analytics_tools


DATASET_ID = "5ce41af9-dd51-4eaa-96b8-87471e221690"


def main():

    # Load the dataset and its analysis results
    service = DatasetChatService()
    dataset_info = service.load_dataset(DATASET_ID)

    analysis_result = dataset_info["analysis_result"]

    # Create tools for this dataset
    tools = create_analytics_tools(analysis_result)

    # Give the tools to the LLM
    llm_with_tools = service.llm.llm.bind_tools(tools)

    # Ask a question
    messages = [
        (
            "human",
            "Which product generated the highest revenue? Use the appropriate tool."
        )
    ]

    response = llm_with_tools.invoke(messages)

    print("\n========== MODEL TOOL CALL ==========")
    print(response.tool_calls)

    # Execute the selected tool
    for tool_call in response.tool_calls:

        selected_tool = {
            tool.name: tool for tool in tools
        }[tool_call["name"]]

        result = selected_tool.invoke(tool_call["args"])

        print("\n========== REAL ANALYTICS RESULT ==========")
        print(result)

        messages.append(response)
        messages.append({
            "role": "tool",
            "content": str(result),
            "tool_call_id": tool_call["id"]
        })

    # Ask the LLM to explain the result
    final_response = llm_with_tools.invoke(messages)

    print("\n========== FINAL ANSWER ==========")
    print(final_response.content)

    print("\n========== AVAILABLE TOOLS ==========")

    for available_tool in tools:
        print(available_tool.name)


if __name__ == "__main__":
    main()
