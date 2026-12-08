"use client";

import { FcGoogle } from "react-icons/fc";
import { useState } from "react";
import { startGoogleAuth } from "./api";

type GoogleAuthButtonProps = {
    mode: "login" | "register";
};

export default function GoogleAuthButton({
    mode,
}: GoogleAuthButtonProps) {
    const [isLoading, setIsLoading] = useState(false);
    const [error, setError] = useState("");

    const handleGoogleAuth = async () => {
        if (isLoading) return;

        setIsLoading(true);
        setError("");

        try {
            const response = await startGoogleAuth();

            window.location.assign(response.authorization_url);
        }catch (err) {
            setError(
                err instanceof Error
                    ? err.message
                    : "Google認証に失敗しました。"
            );

            setIsLoading(false);
        }
    };

    return (
        <div className="space-y-4">
            <div className="flex items-center gap-4">
                <div className="h-px flex-1 bg-zinc-300 dark:bg-zinc-600" />

                <span className="text-sm text-zinc-500">
                    または
                </span>

                <div className="h-px flex-1 bg-zinc-300 dark:bg-zinc-600" />
            </div>

            <button
                type="button"
                onClick={handleGoogleAuth}
                disabled={isLoading}
                className="flex w-full items-center justify-center gap-3 rounded-lg border border-zinc-300 bg-white py-3 text-sm font-medium text-zinc-700 transition-colors hover:bg-zinc-100 dark:border-zinc-600 dark:bg-zinc-800 dark:text-zinc-200 dark:hover:bg-zinc-700 disabled:cursor-not-allowed disabled:opacity-50"
            >
                <FcGoogle size={22} />

                {isLoading
                    ?"認証処理中..."
                    : mode === "login"
                        ? "Googleでログイン"
                        : "Googleで新規登録"
                }
            </button>

            {error && (
                <div
                    role="alert"
                    className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-600 dark:border-red-900 dark:bg-red-950 dark:text-red-300"
                >
                    {error}
                </div>
            )}
        </div>
    )
}