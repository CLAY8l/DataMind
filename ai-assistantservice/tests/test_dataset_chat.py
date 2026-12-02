from app.services.dataset_chat_service import DatasetChatService


DATASET_ID = "5ce41af9-dd51-4eaa-96b8-87471e221690"


def main():
    service = DatasetChatService()

    # Create a persistent conversation
    conversation_id = service.create_conversation(DATASET_ID)

    print("Conversation ID:", conversation_id)

    # Ask a question using the tool-calling architecture
    response = service.chat(
        dataset_id=DATASET_ID,
        conversation_id=conversation_id,
        user_question="What are the names of the columns in my dataset?"
    )

    print("\n========== CHAT ANSWER ==========")
    print(response["answer"])

    print("\n========== EXECUTED TOOLS ==========")
    for result in response["tool_results"]:
        print(result)

    # Verify that messages were saved
    conversation = service.get_conversation(conversation_id)

    print("\n========== SAVED CONVERSATION ==========")
    print("Number of messages:", len(conversation["messages"]))


if __name__ == "__main__":
    main()
    