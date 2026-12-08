export interface ConversationMessage {
  message_id: string;
  role: "user" | "assistant";
  content: string;
  status: "pending" | "completed" | "failed";
  timestamp: string;
}

export interface ConversationResponse {
  conversation_id: string;
  dataset_id: string;
  messages: ConversationMessage[];
}

export interface ToolResult {
  tool: string;
  result: unknown;
}

export interface ChatResponse {
  dataset_id: string;
  conversation_id: string;
  answer: string;
  tool_results: ToolResult[];
}
