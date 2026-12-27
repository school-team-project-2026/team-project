"use client";

import { useAuth } from "@/features/auth/AuthProvider";

export function ProfileSummaryCard() {
    const { user } = useAuth();

    if (!user) return null;

    const displayName = user.display_name;

    return (
        <section className="flex min-w-0 flex-col gap-3 rounded-2xl border border-zinc-200 bg-white p-3 sm:flex-row sm:flex-wrap sm:items-center sm:justify-between sm:gap-4 sm:p-5 dark:border-zinc-700 dark:bg-zinc-800">

            <div className="flex min-w-0 items-center gap-3 sm:gap-4">

                {/* プロフィールアイコン */}
                <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-full bg-indigo-100 text-lg font-bold text-indigo-600 sm:h-14 sm:w-14 dark:bg-indigo-900 dark:text-indigo-300">
                    {Array.from(displayName)[0] ?? "?"}
                </div>

                {/* ユーザー情報 */}
                <div className="min-w-0">

                    <h2 className="text-base font-bold text-zinc-900 [overflow-wrap:anywhere] dark:text-zinc-100">
                        {displayName}
                    </h2>

                    <p className="mt-1 text-xs text-zinc-500 dark:text-zinc-400">
                        ログイン中のアカウント
                    </p>

                </div>

            </div>

            <span className="text-xs text-zinc-500 dark:text-zinc-400">
                プロフィール編集は準備中です
            </span>

        </section>
    );
}