import type { AuthResult } from "./types";

export const AUTH_MESSAGES: Record<AuthResult, string> = {
    success: "Google認証が完了しました。",
    cancelled: "Google認証がキャンセルされました。",
    failed: "Google認証に失敗しました。",
    invalid_flow: "認証手続きが無効です。もう一度お試しください。",
    unavailable: "現在Google認証を利用できません。",
    invitation_unavailable: "有効な招待コードが必要です。",
    conflict: "アカウント情報が競合しています。",
    account_unavailable:"このアカウントは利用できません",
};

export function isAuthResult(
    value: string
): value is AuthResult {
    return Object.prototype.hasOwnProperty.call(
        AUTH_MESSAGES,
        value
    );
}