"use client";

import type { RecommendationHistory } from "./types";

type RecommendationHistoryCardProps = {
    history: RecommendationHistory;
    disabled?: boolean;
    onView: (id: string) => void;
    onDelete: (id: string) => void;
};

export default function RecommendationHistoryCard({
    history,
    disabled = false,
    onView,
    onDelete,
}: RecommendationHistoryCardProps) {
    const createdAt = new Date(
        history.created_at
    ).toLocaleString("ja-JP", {
        year: "numeric",
        month: "2-digit",
        day: "2-digit",
        hour: "2-digit",
        minute: "2-digit"
    });
    return (
        <article className="min-w-0 space-y-4 rounded-xl border border-zinc-200 bg-white p-5 dark:border-zinc-700 dark:bg-zinc-800">
            <div className="flex flex-wrap items-center justify-between gap-2">
                <h3 className="break-all text-lg font-bold">
                    {history.interest_text}
                </h3>

                <span className="text-xs text-zinc-500">
                    {createdAt}
                </span>
            </div>

            <div className="space-y-1">
                <p className="text-xs text-zinc-500">
                    好きな理由
                </p>

                <p className="line-clamp-3 whitespace-pre-wrap break-all text-sm text-zinc-700 dark:text-zinc-300">
                    {history.liked_aspects || "入力されていません。"}
                </p>
            </div>

            <div className="flex items-center justify-between">
                <span className="text-sm text-zinc-500">
                    推薦された趣味
                </span>

                <span className="text-sm font-medium">
                    {history.recommendations.length}件
                </span>
            </div>

            <div className="flex justify-end gap-2 border-t border-zinc-200 pt-4 dark:border-zinc-700">
                <button
                    type ="button"
                    onClick={() => onView(history.id)}
                    disabled={disabled}
                    className="rounded-lg border border-zinc-300 px-4 py-2 text-sm hover:bg-zinc-100 dark:border-zinc-600 dark:hover:bg-zinc-700 disabled:cursor-not-allowed disabled:opacity-50"
                >
                    詳細を見る
                </button>

                <button
                    type="button"
                    onClick={() => onDelete(history.id)}
                    disabled={disabled}
                    className="rounded-lg border border-red-300 px-4 py-2 text-sm text-red-600 hover:bg-red-50 dark:border-red-900 dark:text-red-400 dark:hover:bg-red-950 disabled:cursor-not-allowed disabled:opacity-50"
                >
                    削除
                </button>
            </div>
        </article>
    )
}