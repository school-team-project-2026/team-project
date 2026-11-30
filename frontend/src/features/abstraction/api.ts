import type {
  RecommendationRequest,
  RecommendationResponse,
} from "./types";

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";

export async function fetchRecommendations(
  data: RecommendationRequest
): Promise<RecommendationResponse> {
  const response = await fetch(
    `${API_BASE_URL}/recommendations`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(data),
    }
  );

  if (!response.ok) {
    throw new Error("分析に失敗しました");
  }

  return await response.json();
}