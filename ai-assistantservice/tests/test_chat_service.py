from app.services.dataset_chat_service import DatasetChatService

service = DatasetChatService()

dataset = service.load_dataset(
    "5ce41af9-dd51-4eaa-96b8-87471e221690"
)

print("Dataset ID:", dataset["dataset_id"])
print("Dataset shape:", dataset["dataset"].shape)
print("Dataset columns:", dataset["dataset"].columns.tolist())
print("Previous KPI results:")
print(dataset["analysis_result"]["kpi_results"])  

question = "Which product generated the most revenue?"

result = service.understand_question(question)

print("\nQuestion:", question)
print("Classification:", result)


answer = service.execute_question(
    intent=result["intent"],
    dataset_info=dataset
)

print("\nAnswer:", answer)