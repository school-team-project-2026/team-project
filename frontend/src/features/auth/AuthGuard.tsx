"use client";

import { useEffect, type ReactNode } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "./AuthProvider";
import { isAuthResult } from "./authMessages";

export default function AuthGuard({
    children,
}: {
    children: ReactNode;
}) {
    const router = useRouter();

    const {
        isAuthenticated,
        isLoading,
        error,
        refreshUser,
    } = useAuth();

    useEffect(() => {
        if (!isLoading && !isAuthenticated && !error) {
            const params = new URLSearchParams(window.location.search);
            const authResult = params.get("auth");

            if (authResult && isAuthResult(authResult) && authResult !== "success") {
                router.replace(
                    `/login?auth=${encodeURIComponent(authResult)}`
                );
            }else {
                router.replace("/login");
            }
        }
    }, [isLoading, isAuthenticated, error, router]);

    if (isLoading) {
        return (
            <div className="flex min-h-dvh items-center justify-center">
                <p className="text-sm text-zinc-500">
                    認証状態を確認しています...
                </p>
            </div>
        );
    }

    if (error && !isAuthenticated) {
        return (
            <div className="flex min-h-dvh flex-col items-center justify-center gap-4">
                <p role="alert" className="text-sm text-red-600">
                    {error}
                </p>

                <button
                    type="button"
                    onClick={() => void refreshUser()}
                    className="rounded-lg bg-green-600 px-4 py-2 text-white"
                >
                    再試行
                </button>
            </div>
        );
    }

    if (!isAuthenticated) {
        return null;
    }

    return <>{children}</>;
}