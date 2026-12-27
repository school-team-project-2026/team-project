"use client";

import { useState, useEffect } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";

import type { RecommendationHistory } from "@/features/abstraction/types";

import { getRecommendationHistory } from "@/features/abstraction/api";

import AnalysisResult from "@/features/abstraction/AnalysisResult";

export default function RecommendationHistoryDetailPage() {
    const { id } = useParams<{ id: string }>();

    const [history, setHistory] =
        useState<RecommendationHistory | null>(null);

    const [isLoading, setIsLoading] = useState(true);
    const [error, setError] = useState("");
    const [refreshKey, setRefreshKey] = useState(0);

    useEffect(() => {
        let cancelled = false;

        const loadHistory = async () => {
            try {
                const data = await getRecommendationHistory(id);

                if (cancelled) return;

                setHistory(data);
                setError("");
            } catch (err) {
                if (cancelled) return;

                setHistory(null);

                setError(
                    err instanceof Error
                        ? err.message
                        : "推薦履歴の取得に失敗しました。"
                );
            } finally {
                if (!cancelled) {
                    setIsLoading(false);
                }
            }
        };

        void loadHistory();

        return () => {
            cancelled = true;
        };
    }, [id, refreshKey]);

    // 推薦履歴の再取得
    const handleRefresh = () => {
        if (isLoading) return;

        setError("");
        setIsLoading(true);
        setRefreshKey((prev) => prev + 1);
    };

    return (
        <div className="mx-auto w-full min-w-0 max-w-3xl space-y-4 sm:space-y-6">

            <Link
                href="/abstraction/history"
                className="inline-flex min-h-11 items-center rounded-lg border border-zinc-300 px-4 py-2 text-sm hover:bg-zinc-100 dark:border-zinc-600 dark:hover:bg-zinc-700"
            >
                ← 推薦履歴に戻る
            </Link>

            <h1 className="text-xl font-bold sm:text-2xl">
                過去の分析結果
            </h1>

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
                    className="space-y-4 rounded-xl border border-red-200 bg-red-50 p-3 sm:p-5 dark:border-red-900 dark:bg-red-950"
                >
                    <p className="text-sm text-red-600 [overflow-wrap:anywhere] dark:text-red-400">
                        {error}
                    </p>

                    <button
                        type="button"
                        onClick={handleRefresh}
                        className="min-h-11 rounded-lg border border-zinc-300 px-4 py-2 text-sm dark:border-zinc-600"
                    >
                        再取得
                    </button>
                </div>
            ) : history && history.id === id ? (
                <>
                    {/* 分析時の入力内容 */}
                    <div className="min-w-0 space-y-4 rounded-xl border border-zinc-200 bg-white p-3 sm:p-5 dark:border-zinc-700 dark:bg-zinc-800">

                        <div>
                            <p className="text-sm text-zinc-500">
                                分析した趣味
                            </p>

                            <h2 className="text-lg font-bold [overflow-wrap:anywhere] sm:text-xl">
                                {history.interest_text}
                            </h2>
                        </div>

                        <div>
                            <p className="text-sm text-zinc-500">
                                好きな理由
                            </p>

                            <p className="whitespace-pre-wrap text-sm leading-relaxed [overflow-wrap:anywhere] sm:text-base">
                                {history.liked_aspects ||
                                    "入力されていません。"}
                            </p>
                        </div>

                        <p className="text-xs text-zinc-500">
                            分析日時：
                            {new Date(
                                history.created_at
                            ).toLocaleString("ja-JP")}
                        </p>
                    </div>

                    {/* 分析結果 */}
                    <AnalysisResult
                        key={history.id}
                        result={history}
                        historyId={history.id}
                    />
                </>
            ) : (
                <p
                    role="status"
                    className="py-12 text-center text-sm text-zinc-500"
                >
                    分析結果を取得しています...
                </p>
            )}
        </div>
    );
}