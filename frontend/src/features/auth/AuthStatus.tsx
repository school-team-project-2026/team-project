"use client";

import Link from "next/link";
import { useAuth } from "./AuthProvider";

export default function AuthStatus() {
    const {
        user,
        isLoading,
        isAuthenticated,
        error,
        logout,
    } = useAuth();

    if (isLoading) {
        return (
            <span className="text-sm text-zinc-500">
                認証確認中...
            </span>
        );
    }

    if(error && !user) {
        return (
            <span role="alert" className="text-sm text-red-600">
                認証状態を確認できませんでした。
            </span>
        );
    }

    if (!isAuthenticated || !user) {
        return (
            <Link
                href="/login"
                className="rounded-lg bg-green-600 px-4 py-2 text-sm font-medium text-white hover:bg-green-700"
            >
                ログイン
            </Link>
        );
    }

    return (
        <div className="flex items-center gap-3">
            <span className="text-sm font-medium">
                {user.display_name}
            </span>

            <button
                type="button"
                onClick={() => void logout()}
                className="rounded-lg border border-zinc-300 px-4 py-2 text-sm font-medium hover:bg-zinc-100 dark:border-zinc-600 dark:hover:bg-zinc-800"
            >
                ログアウト
            </button>

            {error && (
                <span role="alert" className="text-sm text-red-600">
                    {error}
                </span>
            )}
        </div>
    )
}

