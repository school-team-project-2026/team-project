import type {
    User,
    GoogleStartRequest,
    GoogleStartResponse,
    AuthErrorResponse,
}from "./types";

const API_BASE_URL = 
    process.env.NEXT_PUBLIC_API_BASE_URL ??
    "http://localhost:8000";

export async function startGoogleAuth(
    request: GoogleStartRequest = {}
): Promise<GoogleStartResponse> {
    const response = await fetch(
        `${API_BASE_URL}/auth/google/start`,
        {
            method: "POST",
            credentials: "include",
            headers: {
                "Content-Type": "application/json",
                "X-Hobbix-CSRF": "1",
            },
            body: JSON.stringify(request),
        }
    );

    if (!response.ok) {
        const error: AuthErrorResponse | null =
            await response.json().catch(() => null);

        throw new Error(
            error?.detail || "Google認証の開始に失敗しました。"
        );
    }

    return response.json();
}

export async function getCurrentUser(): Promise<User | null> {
    const response = await fetch(
        `${API_BASE_URL}/auth/me`,
        {
            method: "GET",
            credentials: "include",
            cache: "no-store",
        }
    );

    if(response.status === 401){
        return null;
    }

    if(!response.ok) {
        throw new Error("ユーザー情報の取得に失敗しました。");
    }

    return response.json();
}

export async function logout(): Promise<void> {
    const response = await fetch(
        `${API_BASE_URL}/auth/logout`,
        {
            method: "POST",
            credentials: "include",
            headers:{
                "X-Hobbix-CSRF": "1",
            },
        }
    );

    if(!response.ok) {
        throw new Error("ログアウトに失敗しました。");
    }
}