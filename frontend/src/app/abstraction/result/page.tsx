"use client";

import {
    useState,
    useEffect,
    Suspense,
} from "react";

import { useSearchParams } from "next/navigation";
import Link from "next/link";

import type {
    RecommendationHistory,
} from "@/features/abstraction/types";

import {
    getRecommendationHistory,
} from "@/features/abstraction/api";

import AnalysisResult from "@/features/abstraction/AnalysisResult";

// 推薦履歴IDの取得
function ResultContent() {
    const searchParams = useSearchParams();

    const historyId = searchParams.get("id");

    if (!historyId) {
        return (
            <div className="space-y-4 py-12 text-center">
                <p className="text-sm text-zinc-500">
                    分析結果が見つかりません。
                </p>

                <Link
                    href="/abstraction"
                    className="text-sm font-medium text-green-600 hover:underline"
                >
                    趣味分析に戻る
                </Link>
            </div>
        );
    }

    return (
        <ResultDetails
            key={historyId}
            historyId={historyId}
        />
    );
}

// 分析結果の取得・表示
function ResultDetails({
    historyId,
}: {
    historyId: string;
}) {
    const [history, setHistory] =
        useState<RecommendationHistory | null>(null);

    const [isLoading, setIsLoading] =
        useState(true);

    const [error, setError] =
        useState("");

    const [refreshKey, setRefreshKey] =
        useState(0);

    useEffect(() => {
        let cancelled = false;

        const loadResult = async () => {
            try {
                const data =
                    await getRecommendationHistory(
                        historyId
                    );

                if (cancelled) return;

                setHistory(data);
                setError("");
            } catch (err) {
                if (cancelled) return;

                setHistory(null);

                setError(
                    err instanceof Error
                        ? err.message
                        : "分析結果の取得に失敗しました。"
                );
            } finally {
                if (!cancelled) {
                    setIsLoading(false);
                }
            }
        };

        void loadResult();

        return () => {
            cancelled = true;
        };
    }, [historyId, refreshKey]);

    // 分析結果の再取得
    const handleRefresh = () => {
        if (isLoading) return;

        setError("");
        setIsLoading(true);

        setRefreshKey((prev) => prev + 1);
    };

    return (
        <div className="mx-auto w-full min-w-0 max-w-3xl space-y-4 sm:space-y-6">
            {isLoading ? (
                <p
                    role="status"
                    className="py-12 text-center text-sm text-zinc-500"
                >
                    分析結果を取得しています...
                </p>
            ) : error ? (
                <div
                    role="alert"
                    className="space-y-4 rounded-xl border border-red-200 bg-red-50 p-5 dark:border-red-900 dark:bg-red-950"
                >
                    <p className="text-sm text-red-600 dark:text-red-400">
                        {error}
                    </p>

                    <button
                        type="button"
                        onClick={handleRefresh}
                        className="rounded-lg border border-zinc-300 px-4 py-2 text-sm dark:border-zinc-600"
                    >
                        再取得
                    </button>
                </div>
            ) : history ? (
                <AnalysisResult
                    result={history}
                    historyId={history.id}
                />
            ) : (
                <p className="text-center text-sm text-zinc-500">
                    分析結果が見つかりません。
                </p>
            )}

            <Link
                href="/abstraction"
                className="block w-full rounded-xl border border-zinc-300 px-4 py-3 text-center transition hover:bg-zinc-100 dark:border-zinc-700 dark:hover:bg-zinc-800"
            >
                もう一度分析する
            </Link>
        </div>
    );
}

export default function AbstractionResultPage() {
    return (
        <Suspense
            fallback={
                <p className="py-12 text-center text-sm text-zinc-500">
                    読み込み中...
                </p>
            }
        >
            <ResultContent />
        </Suspense>
    );
}