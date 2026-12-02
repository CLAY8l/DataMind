
from app.services.dataset_chat_service import DatasetChatService


DATASET_ID = "5ce41af9-dd51-4eaa-96b8-87471e221690"


def main():

    service = DatasetChatService()

    # Create a new conversation
    conversation_id = service.create_conversation(DATASET_ID)

    print("Conversation ID:", conversation_id)

    # First question
    response_1 = service.chat(
        dataset_id=DATASET_ID,
        conversation_id=conversation_id,
        user_question="Which product generated the highest revenue?"
    )

    print("\nFirst answer:")
    print(response_1["answer"])

    # Second question
    response_2 = service.chat(
        dataset_id=DATASET_ID,
        conversation_id=conversation_id,
        user_question="How much revenue did it generate?"
    )

    print("\nSecond answer:")
    print(response_2["answer"])

    # Retrieve saved conversation
    conversation = service.get_conversation(conversation_id)

    print("\nSaved messages:")

    for message in conversation["messages"]:
        print(message["role"], ":", message["content"])


if __name__ == "__main__":
    main()
