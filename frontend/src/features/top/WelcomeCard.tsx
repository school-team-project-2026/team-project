"use client";

import Link from "next/link";
import { useAuth } from "@/features/auth/AuthProvider";

export default function WelcomeCard() {
    const { user } = useAuth();

    return (
        <section className="space-y-4 rounded-xl bg-white p-5 shadow-sm dark:bg-zinc-800">

            {/* ログインユーザーへの挨拶 */}
            <div>
                <h2 className="break-words text-lg font-bold text-gray-900 dark:text-zinc-100">
                    {user?.display_name
                        ? `ようこそ、${user.display_name}さん！`
                        : "ようこそ！"}
                </h2>

                <p className="mt-2 text-sm text-gray-500 dark:text-zinc-400">
                    あなたの好きなことから、
                    新しい趣味を見つけましょう。
                </p>
            </div>

            {/* 趣味分析・趣味管理への導線 */}
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                <Link
                    href="/abstraction"
                    className="space-y-2 rounded-lg bg-green-50 p-4 transition-colors hover:bg-green-100 dark:bg-green-950 dark:hover:bg-green-900"
                >
                    <h3 className="font-medium text-green-700 dark:text-green-300">
                        趣味を分析する
                    </h3>

                    <p className="text-xs text-gray-500 dark:text-zinc-400">
                        AIで新しい趣味を見つける
                    </p>
                </Link>

                <Link
                    href="/abstraction/interests"
                    className="space-y-2 rounded-lg bg-indigo-50 p-4 transition-colors hover:bg-indigo-100 dark:bg-indigo-950 dark:hover:bg-indigo-900"
                >
                    <h3 className="font-medium text-indigo-700 dark:text-indigo-300">
                        マイ趣味を管理
                    </h3>

                    <p className="text-xs text-gray-500 dark:text-zinc-400">
                        自分の好きな趣味を登録する
                    </p>
                </Link>
            </div>

        </section>
    );
}