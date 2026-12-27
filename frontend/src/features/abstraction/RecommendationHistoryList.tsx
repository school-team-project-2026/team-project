"use client";

import type { RecommendationHistory } from "./types";

import RecommendationHistoryCard from "./RecommendationHistoryCard";

type RecommendationHistoryListProps = {
    histories: RecommendationHistory[];
    isLoading: boolean;
    isDeleting: boolean;
    error: string;
    page: number;
    hasNextPage: boolean;
    onView: (id: string) => void;
    onDelete: (id: string) => void;
    onNextPage: () => void;
    onPreviousPage: () => void;
    onRefresh: () => void;
};

export default function RecommendationHistoryList({
    histories,
    isLoading,
    isDeleting,
    error,
    page,
    hasNextPage,
    onView,
    onDelete,
    onNextPage,
    onPreviousPage,
    onRefresh,
}: RecommendationHistoryListProps) {
    const isDisabled = isLoading || isDeleting;

    if (isLoading) {
        return (
            <div
                role="status"
                className="py-12 text-center text-sm text-zinc-500"
            >
                推薦履歴を取得しています...
            </div>
        );
    }

    return (
        <section className="min-w-0 space-y-4 sm:space-y-6">

            <div className="flex flex-wrap items-center justify-between gap-3">
                <h2 className="text-lg font-bold sm:text-xl">
                    推薦履歴
                </h2>

                <button
                    type="button"
                    onClick={onRefresh}
                    disabled={isDisabled}
                    className="min-h-11 rounded-lg border border-zinc-300 px-4 py-2 text-sm hover:bg-zinc-100 dark:border-zinc-600 dark:hover:bg-zinc-700 disabled:opacity-50"
                >
                    再取得
                </button>
            </div>

            {/* エラー表示 */}
            {error && (
                <div
                    role="alert"
                    className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-600 [overflow-wrap:anywhere] sm:p-4 dark:border-red-900 dark:bg-red-950 dark:text-red-400"
                >
                    {error}
                </div>
            )}

            {/* 推薦履歴一覧 */}
            {histories.length === 0 ? (
                !error && (
                    <div className="rounded-xl border border-dashed border-zinc-300 px-4 py-8 text-center sm:p-10 dark:border-zinc-600">

                        <h3 className="font-medium">
                            推薦履歴がありません
                        </h3>

                        <p className="mt-2 text-sm text-zinc-500">
                            趣味を分析すると、ここに推薦履歴が表示されます。
                        </p>
                    </div>
                )
            ) : (
                <div className="grid min-w-0 grid-cols-1 gap-3 xl:grid-cols-2 xl:gap-4">

                    {histories.map((history) => (
                        <RecommendationHistoryCard
                            key={history.id}
                            history={history}
                            disabled={isDisabled}
                            onView={onView}
                            onDelete={onDelete}
                        />
                    ))}
                </div>
            )}

            {/* ページ切り替え */}
            {(page > 1 || hasNextPage) && (
                <div className="flex flex-wrap items-center justify-center gap-3 sm:gap-4">

                    <button
                        type="button"
                        onClick={onPreviousPage}
                        disabled={isDisabled || page <= 1}
                        className="min-h-11 rounded-lg border border-zinc-300 px-4 py-2 text-sm hover:bg-zinc-100 dark:border-zinc-600 dark:hover:bg-zinc-700 disabled:cursor-not-allowed disabled:opacity-50"
                    >
                        前へ
                    </button>

                    <span className="text-sm font-medium">
                        {page}ページ
                    </span>

                    <button
                        type="button"
                        onClick={onNextPage}
                        disabled={isDisabled || !hasNextPage}
                        className="min-h-11 rounded-lg border border-zinc-300 px-4 py-2 text-sm hover:bg-zinc-100 dark:border-zinc-600 dark:hover:bg-zinc-700 disabled:cursor-not-allowed disabled:opacity-50"
                    >
                        次へ
                    </button>
                </div>
            )}
        </section>
    );
}