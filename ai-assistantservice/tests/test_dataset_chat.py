
from app.services.dataset_chat_service import DatasetChatService


DATASET_ID = "5ce41af9-dd51-4eaa-96b8-87471e221690"

service = DatasetChatService()

response = service.chat(
    dataset_id=DATASET_ID,
    user_question="What are the names of the columns in my dataset?"
)

print("\n========== CHAT ANSWER ==========")
print(response["answer"])

print("\n========== EXECUTED TOOLS ==========")
for result in response["tool_results"]:
    print(result)
