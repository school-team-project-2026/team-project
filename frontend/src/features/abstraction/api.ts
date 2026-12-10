import type {
  RecommendationRequest,
  RecommendationResponse,
  RecommendationHistory,
} from "./types";

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";

const RECOMMENDATION_HISTORY_URL =
    `${API_BASE_URL}/recommendation-history`;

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
};

function handleHistoryApiError(response: Response): never {
    switch (response.status) {
      case 401:
        throw new Error("ログインが必要です。");

      case 403:
        throw new Error("この操作は許可されていません。");

      case 404:
        throw new Error("推薦履歴が見つかりません。");

      case 422:
        throw new Error("入力内容を確認してください。");

      case 503:
        throw new Error("現在、分析サービスを利用できません。時間をおいて再度お試しください。");

      default:
        throw new Error("推薦履歴の処理に失敗しました。");
    }
}

export async function createRecommendationHistory(
  data: RecommendationRequest
): Promise<RecommendationHistory> {
  const response = await fetch(
    RECOMMENDATION_HISTORY_URL,
    {
      method: "POST",
      credentials: "include",
      headers: {
        "Content-Type": "application/json",
        "X-Hobbix-CSRF": "1",
      },

      body: JSON.stringify(data),
    }
  );

  if (!response.ok) {
    handleHistoryApiError(response);
  }

  return await response.json();
}

export async function getRecommendationHistories(
  limit = 20,
  offset = 0
): Promise<RecommendationHistory[]> {
  const params = new URLSearchParams({
    limit: String(limit),
    offset: String(offset),
  });

  const response = await fetch(
    `${RECOMMENDATION_HISTORY_URL}?${params}`,
    {
      method: "GET",
      credentials: "include",
      cache: "no-store",
    }
  );

  if (!response.ok) {
    handleHistoryApiError(response);
  }

  return await response.json();
}

export async function getRecommendationHistory(
  id: string
): Promise<RecommendationHistory> {
  const response = await fetch(
    `${RECOMMENDATION_HISTORY_URL}/${encodeURIComponent(id)}`,
    {
      method: "GET",
      credentials: "include",
      cache: "no-store",
    }
  );

  if (!response.ok) {
    handleHistoryApiError(response);
  }

  return await response.json();
}

export async function deleteRecommendationHistory(
  id: string
): Promise<void> {
  const response = await fetch(
    `${RECOMMENDATION_HISTORY_URL}/${encodeURIComponent(id)}`,
    {
      method: "DELETE",
      credentials: "include",
      headers: {
        "X-Hobbix-CSRF": "1",
      },
    }
  );

  if(!response.ok) {
    handleHistoryApiError(response);
  }
}