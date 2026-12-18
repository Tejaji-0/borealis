const API_BASE_URL = process.env.REACT_APP_API_URL || "http://localhost:8000/api";

export interface ChatMessage {
  role: "user" | "assistant" | "system";
  content: string;
  timestamp?: string;
}

export interface ChatRequest {
  messages: ChatMessage[];
  model?: string;
  temperature?: number;
  max_tokens?: number;
  tools?: string[];
}

export interface ChatResponse {
  id: string;
  message: ChatMessage;
  model: string;
  stop_reason?: string;
  usage?: Record<string, number>;
}

export interface HealthResponse {
  status: "healthy" | "degraded";
  ollama_available: boolean;
  models: string[];
}

export interface Agent {
  name: string;
  description: string;
  model: string;
  tools: string[];
}

export interface ModelsResponse {
  models: string[];
}

export interface AgentsResponse {
  agents: Agent[];
}

class ApiClient {
  private baseUrl: string;

  constructor(baseUrl: string = API_BASE_URL) {
    this.baseUrl = baseUrl;
  }

  async health(): Promise<HealthResponse> {
    const response = await fetch(`${this.baseUrl}/health`);
    if (!response.ok) throw new Error("Health check failed");
    return response.json();
  }

  async chat(request: ChatRequest): Promise<ChatResponse> {
    const response = await fetch(`${this.baseUrl}/chat`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(request),
    });

    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.detail || "Chat request failed");
    }

    return response.json();
  }

  async generate(request: ChatRequest): Promise<ChatResponse> {
    const response = await fetch(`${this.baseUrl}/generate`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(request),
    });

    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.detail || "Generate request failed");
    }

    return response.json();
  }

  async getModels(): Promise<string[]> {
    const response = await fetch(`${this.baseUrl}/chat/models`);
    if (!response.ok) throw new Error("Failed to fetch models");
    const data: ModelsResponse = await response.json();
    return data.models;
  }

  async getAgents(): Promise<Agent[]> {
    const response = await fetch(`${this.baseUrl}/chat/agents`);
    if (!response.ok) throw new Error("Failed to fetch agents");
    const data: AgentsResponse = await response.json();
    return data.agents;
  }
}

export const apiClient = new ApiClient();
