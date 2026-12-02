
from app.tools.conversation_registry import ConversationRegistry


registry = ConversationRegistry()

# 1. Create a conversation
dataset_id = "5ce41af9-dd51-4eaa-96b8-87471e221690"

conversation_id = registry.create(dataset_id)

print("\nConversation created:")
print(conversation_id)


# 2. Save the first user message
registry.add_message(
    conversation_id,
    "user",
    "Which product generated the highest revenue?"
)


# 3. Save the assistant response
registry.add_message(
    conversation_id,
    "assistant",
    "Laptop generated the highest revenue: $1,425."
)


# 4. Retrieve the conversation
conversation = registry.get(conversation_id)

print("\nComplete conversation:")
print(conversation)


# 5. Retrieve history for the LLM
history = registry.get_history(conversation_id)

print("\nConversation history:")
print(history)
