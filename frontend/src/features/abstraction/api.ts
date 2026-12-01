import type {
  RecommendationRequest,
  RecommendationResponse,
} from "./types";

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";

export async function fetchRecommendations(
  data: RecommendationRequest
): Promise<RecommendationResponse> {
  let response: Response;
  
  try {
    response = await fetch(
      `${API_BASE_URL}/recommendations`,
      {
        method:"POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify(data),
      }
    );
  }catch {
    throw new Error("サーバーとの通信に失敗しました。");
  }

  if (!response.ok) {
    switch (response.status) {
      case 422:
        throw new Error("入力内容を確認してください。");

      case 503:
        throw new Error("現在、分析サービスを利用できません。時間をおいて再度お試しください。");

      case 500:
        throw new Error("処理中にエラーが発生しました。");
      
        default:
          throw new Error("分析に失敗しました。");
    }
  }

  return await response.json();
}