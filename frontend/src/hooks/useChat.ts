import { useState, useCallback, useRef } from "react";
import { apiClient, ChatMessage, ChatResponse } from "../services/api";
import { wsClient, StreamingMessage } from "../services/websocket";

export interface UseChat {
  messages: ChatMessage[];
  isLoading: boolean;
  error: string | null;
  model: string;
  setModel: (model: string) => void;
  temperature: number;
  setTemperature: (temp: number) => void;
  sendMessage: (content: string, useStream: boolean) => Promise<void>;
  clearMessages: () => void;
}

export function useChat(): UseChat {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [model, setModel] = useState("");
  const [temperature, setTemperature] = useState(0.7);
  const streamBufferRef = useRef<string>("");
  const streamIdRef = useRef<string>("");

  const clearMessages = useCallback(() => {
    setMessages([]);
    setError(null);
    streamBufferRef.current = "";
  }, []);

  const sendMessage = useCallback(
    async (content: string, useStream: boolean = true) => {
      if (!content.trim()) return;

      try {
        setError(null);
        setIsLoading(true);

        const userMessage: ChatMessage = {
          role: "user",
          content,
          timestamp: new Date().toISOString(),
        };

        setMessages((prev) => [...prev, userMessage]);

        const conversationMessages = [
          ...messages,
          userMessage,
        ];

        if (useStream) {
          streamBufferRef.current = "";
          streamIdRef.current = `stream-${Date.now()}`;

          let fullResponse = "";

          await wsClient.streamChat(
            conversationMessages.map((m) => ({
              role: m.role,
              content: m.content,
            })),
            (message: StreamingMessage) => {
              if (!message.done) {
                fullResponse += message.delta;
                streamBufferRef.current = fullResponse;

                setMessages((prev) => {
                  const newMessages = [...prev];
                  if (newMessages[newMessages.length - 1]?.role === "assistant") {
                    newMessages[newMessages.length - 1].content = fullResponse;
                  } else {
                    newMessages.push({
                      role: "assistant",
                      content: fullResponse,
                      timestamp: new Date().toISOString(),
                    });
                  }
                  return newMessages;
                });
              } else {
                setIsLoading(false);
              }
            },
            (errorMsg: string) => {
              setError(errorMsg);
              setIsLoading(false);
            },
            temperature
          );
        } else {
          const response: ChatResponse = await apiClient.chat({
            messages: conversationMessages,
            model,
            temperature,
          });

          const assistantMessage: ChatMessage = {
            role: "assistant",
            content: response.message.content,
            timestamp: response.message.timestamp,
          };

          setMessages((prev) => [...prev, assistantMessage]);
          setIsLoading(false);
        }
      } catch (err) {
        const errorMessage =
          err instanceof Error ? err.message : "An error occurred";
        setError(errorMessage);
        setIsLoading(false);
      }
    },
    [messages, model, temperature]
  );

  return {
    messages,
    isLoading,
    error,
    model,
    setModel,
    temperature,
    setTemperature,
    sendMessage,
    clearMessages,
  };
}
