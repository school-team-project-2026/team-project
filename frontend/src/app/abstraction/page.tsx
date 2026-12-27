import Link from "next/link";

import HobbyInput from "@/features/abstraction/HobbyInput";
import RecentRecommendationHistory from "@/features/abstraction/RecentRecommendationHistory";

export default function AbstractionHome() {
    return (
        <div className="mx-auto mt-8 max-w-3xl space-y-6">

            {/* ページタイトル・趣味管理 */}
            <div className="flex flex-wrap items-center justify-between gap-3">
                <h1 className="text-2xl font-bold">
                    趣味分析
                </h1>

                <Link
                    href="/abstraction/interests"
                    className="rounded-lg border border-green-600 px-4 py-2 text-sm font-medium text-green-600 transition-colors hover:bg-green-50 dark:border-green-400 dark:text-green-400 dark:hover:bg-green-950"
                >
                    マイ趣味を管理
                </Link>
            </div>

            {/* 趣味分析フォーム */}
            <HobbyInput />

            {/* 最近の分析履歴 */}
            <RecentRecommendationHistory />

        </div>
    );
}