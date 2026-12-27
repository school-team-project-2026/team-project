"use client";

import Link from "next/link";
import { BiLogOut } from "react-icons/bi";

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
            <span
                role="status"
                className="text-xs text-slate-300 sm:text-sm"
            >
                認証確認中...
            </span>
        );
    }

    if (error && !user) {
        return (
            <span
                role="alert"
                className="min-w-0 text-right text-xs text-red-300"
            >
                認証状態を確認できませんでした。
            </span>
        );
    }

    if (!isAuthenticated || !user) {
        return (
            <Link
                href="/login"
                className="flex min-h-11 shrink-0 items-center rounded-lg bg-green-600 px-3 text-sm font-medium text-white hover:bg-green-700"
            >
                ログイン
            </Link>
        );
    }

    return (
        <div className="flex min-w-0 flex-col items-end gap-1">
            <div className="flex min-w-0 max-w-full items-center gap-2 sm:gap-3">

                <span
                    title={user.display_name}
                    className="min-w-0 truncate text-xs font-medium text-slate-200 sm:text-sm"
                >
                    {user.display_name}
                </span>

                <button
                    type="button"
                    onClick={() => void logout()}
                    aria-label="ログアウト"
                    title="ログアウト"
                    className="flex min-h-11 min-w-11 shrink-0 items-center justify-center gap-2 rounded-lg border border-slate-600 px-2 text-sm font-medium text-white transition-colors hover:bg-slate-800 sm:px-4"
                >
                    <BiLogOut size={20} />

                    <span className="hidden sm:inline">
                        ログアウト
                    </span>
                </button>
            </div>

            {error && (
                <span
                    role="alert"
                    className="text-right text-xs text-red-300"
                >
                    {error}
                </span>
            )}
        </div>
    );
}