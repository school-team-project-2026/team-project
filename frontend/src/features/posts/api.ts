import type {
    PostResponse,
    PostCreate,
    PostUpdate,
    PostLikeResponse,
    PostFeedRequest,
    PostFeedResponse,
    PostRecommendationShareCreate,
} from "./types";

const API_BASE_URL =
    process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";

const POSTS_URL = `${API_BASE_URL}/posts`;

function handlePostApiError(response: Response): void {
    if (response.ok) return;

    switch (response.status) {
        case 401:
            throw new Error("ログインが必要です。");

        case 403:
            throw new Error("この操作は許可されていません。");

        case 404:
            throw new Error("投稿が見つかりません。");

        case 422:
            throw new Error("入力内容を確認してください。");

        case 500:
            throw new Error("サーバーでエラーが発生しました。");

        default:
            throw new Error("投稿の処理に失敗しました。");
    }
}

export async function getPosts(
    limit = 20,
    offset = 0
): Promise<PostResponse[]> {
    const params = new URLSearchParams({
        limit: String(limit),
        offset: String(offset),
    });

    const response = await fetch(
        `${POSTS_URL}?${params}`,
        {
            method: "GET",
            credentials: "include",
            cache: "no-store",
        }
    );

    handlePostApiError(response);

    return await response.json();
}

export async function createPost(
    data: PostCreate
): Promise<PostResponse> {
    const response = await fetch(
        POSTS_URL,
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

    handlePostApiError(response);

    return await response.json();
}

export async function updatePost(
    id: string,
    data: PostUpdate
): Promise<PostResponse> {
    const response = await fetch(
        `${POSTS_URL}/${encodeURIComponent(id)}`,
        {
            method: "PATCH",
            credentials: "include",
            headers: {
                "Content-Type": "application/json",
                "X-Hobbix-CSRF": "1",
            },
            body: JSON.stringify(data),
        }
    );

    handlePostApiError(response);

    return await response.json();
}

export async function deletePost(
    id: string
): Promise<void> {
    const response = await fetch(
        `${POSTS_URL}/${encodeURIComponent(id)}`,
        {
            method: "DELETE",
            credentials: "include",
            headers: {
                "X-Hobbix-CSRF": "1",
            },
        }
    );

    handlePostApiError(response);
}

export async function setPostLike(
    id: string,
    isLiked: boolean
): Promise<PostLikeResponse> {
    const response = await fetch(
        `${POSTS_URL}/${encodeURIComponent(id)}/like`,
        {
            method: isLiked ? "PUT" : "DELETE",
            credentials: "include",
            headers: {
                "X-Hobbix-CSRF": "1",
            },
        }
    );

    handlePostApiError(response);

    return await response.json();
}

export async function getPostFeed({
    limit = 20,
    cursor,
    hobby_label,
}: PostFeedRequest = {}): Promise<PostFeedResponse> {
    const params = new URLSearchParams({
        limit: String(limit),
    });

    if (cursor) {
        params.set("cursor", cursor);
    }

    if (hobby_label?.trim()) {
        params.set("hobby_label", hobby_label.trim());
    }

    const response = await fetch(
        `${POSTS_URL}/feed?${params.toString()}`,
        {
            method: "GET",
            credentials: "include",
            cache: "no-store",
        }
    );

    handlePostApiError(response);

    return await response.json();
}

// 推薦結果のSNS共有
export async function createRecommendationShare(
    data: PostRecommendationShareCreate
): Promise<PostResponse> {
    let response: Response;

    try {
        response = await fetch(
            `${POSTS_URL}/recommendation-shares`,
            {
                method: "POST",
                credentials: "include",
                headers: {
                    "Content-Type": "application/json",
                    "X-Hobbix-CSRF": "1",
                },
                body: JSON.stringify({
                    history_id: data.history_id,
                    candidate_id: data.candidate_id,
                    content: data.content,
                }),
            }
        );
    } catch {
        throw new Error(
            "サーバーとの通信に失敗しました。"
        );
    }

    switch (response.status) {
        case 404:
            throw new Error(
                "共有する推薦結果が見つかりません。"
            );

        case 409:
            throw new Error(
                "この推薦結果は共有できません。"
            );

        default:
            handlePostApiError(response);
    }

    return await response.json();
}