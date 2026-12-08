import { aiClient } from "../api/client";
import type {
  ChatResponse,
  ConversationResponse,
} from "../../types/assistant";

export async function createConversation(
  datasetId: string,
): Promise<{ conversation_id: string; dataset_id: string }> {
  const response = await aiClient.post("/api/v1/conversations/", {
    dataset_id: datasetId,
  });
  return response.data;
}

export async function getConversation(
  conversationId: string,
): Promise<ConversationResponse> {
  const response = await aiClient.get<ConversationResponse>(
    `/api/v1/conversations/${encodeURIComponent(conversationId)}`,
  );
  return response.data;
}

export async function sendMessage(
  conversationId: string,
  datasetId: string,
  message: string,
): Promise<ChatResponse> {
  const response = await aiClient.post<ChatResponse>(
    `/api/v1/conversations/${encodeURIComponent(conversationId)}/chat`,
    { dataset_id: datasetId, message },
  );
  return response.data;
}
