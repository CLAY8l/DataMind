
from app.services.dataset_chat_service import DatasetChatService


DATASET_ID = "5ce41af9-dd51-4eaa-96b8-87471e221690"


def main():

    service = DatasetChatService()

    # Create a persistent conversation
    conversation_id = service.create_conversation(DATASET_ID)

    # First question
    question_1 = "Which product generated the highest revenue?"

    response_1 = service.chat(
        dataset_id=DATASET_ID,
        conversation_id=conversation_id,
        user_question=question_1
    )

    print("\n========== FIRST QUESTION ==========")
    print(question_1)

    print("\n========== FIRST ANSWER ==========")
    print(response_1["answer"])

    # Second question: refers to the previous answer
    question_2 = "How much revenue did it generate?"

    response_2 = service.chat(
        dataset_id=DATASET_ID,
        conversation_id=conversation_id,
        user_question=question_2
    )

    print("\n========== SECOND QUESTION ==========")
    print(question_2)

    print("\n========== SECOND ANSWER ==========")
    print(response_2["answer"])

    print("\n========== SECOND QUESTION TOOLS ==========")
    for result in response_2["tool_results"]:
        print(result)

    # Verify persisted conversation history
    conversation = service.get_conversation(conversation_id)

    print("\n========== PERSISTED CONVERSATION ==========")
    for message in conversation["messages"]:
        print(f"{message['role']}: {message['content']}")


if __name__ == "__main__":
    main()
