"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";

import RecommendationHistoryList from "@/features/abstraction/RecommendationHistoryList";

import { useRecommendationHistory } from "@/features/abstraction/useRecommendationHistory";

export default function RecommendationHistoryPage() {
    const router = useRouter();

    const {
        histories,
        isLoading,
        isDeleting,
        error,
        page,
        hasNextPage,
        nextPage,
        previousPage,
        refreshHistories,
        removeHistory,
    } = useRecommendationHistory();

    const handleView = (id: string) => {
        router.push(
            `/abstraction/history/${encodeURIComponent(id)}`
        );
    };

    const handleDelete = async (id: string) => {
        if (isLoading || isDeleting) return;

        const confirmed = window.confirm(
            "この推薦履歴を削除しますか？"
        );

        if (!confirmed) return;

        await removeHistory(id);
    };

    return (
        <div className="mx-auto max-w-5xl space-y-6">
            <Link
                href="/abstraction"
                className="inline-flex rounded-lg border border-zinc-300 px-4 py-2 text-sm hover:bg-zinc-100 dark:border-zinc-600 dark:hover:bg-zinc-700"
            >
                ←抽象化画面に戻る
            </Link>

            <div>
                <h1 className="text-2xl font-bold">
                    過去の分析結果
                </h1>

                <p className="mt-2 text-sm text-zinc-500">
                    之までに分析した趣味の推薦結果を確認できます。
                </p>
            </div>

            <RecommendationHistoryList
                histories={histories}
                isLoading={isLoading}
                isDeleting={isDeleting}
                error={error}
                page={page}
                hasNextPage={hasNextPage}
                onView={handleView}
                onDelete={handleDelete}
                onNextPage={nextPage}
                onPreviousPage={previousPage}
                onRefresh={refreshHistories}
            />
        </div>
    );
}