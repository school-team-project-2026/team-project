import type {
    InterestItem,
    InterestItemCreate,
    InterestItemUpdate,
} from "./types";

const API_BASE_URL =
    process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

const INTEREST_ITEMS_URL = `${API_BASE_URL}/interest-items`;

function handleApiError(response: Response): void {
    if (response.ok) return;

    switch (response.status) {
        case 401:
            throw new Error("ログインが必要です。");
        
        case 403:
            throw new Error("リクエストが拒否されました。");
        
        case 404:
            throw new Error("指定された趣味が見つかりません。");
        
        case 422:
            throw new Error("入力内容を確認してください。");
        
        default:
            throw new Error("趣味データの処理に失敗しました。");
    }
}

export async function getInterestItems(): Promise<InterestItem[]> {
    const response = await fetch(INTEREST_ITEMS_URL, {
        method: "GET",
        credentials: "include",
        cache: "no-store",
    });

    handleApiError(response);

    return response.json();
}

export async function createInterestItem(
    data: InterestItemCreate
): Promise<InterestItem> {
    const response = await fetch(INTEREST_ITEMS_URL, {
        method: "POST",
        credentials:"include",
        headers: {
            "Content-Type": "application/json",
            "X-Hobbix-CSRF": "1",
        },
        body: JSON.stringify(data),
    });

    handleApiError(response);

    return response.json();
}

export async function getInterestItem(
    id: number
): Promise<InterestItem> {
    const response = await fetch(
        `${INTEREST_ITEMS_URL}/${id}`,
        {
            method: "GET",
            credentials: "include",
            cache: "no-store",
        }
    );

    handleApiError(response);

    return response.json();
}

export async function updateInterestItem(
    id:number,
    data: InterestItemUpdate
): Promise<InterestItem> {
    const response = await fetch(
        `${INTEREST_ITEMS_URL}/${id}`,
        {
            method: "PATCH",
            credentials:"include",
            headers: {
                "Content-Type": "application/json",
                "X-Hobbix-CSRF": "1",
            },
            body: JSON.stringify(data),
        }
    );
        handleApiError(response);

        return response.json();
}

export async function deleteInterestItem(
    id:number
): Promise<void> {
    const response = await fetch(
        `${INTEREST_ITEMS_URL}/${id}`,
        {
            method: "DELETE",
            credentials: "include",
            headers: {
                "X-Hobbix-CSRF": "1",
            },
        }
    );

    handleApiError(response);
}