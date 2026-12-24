"use client";

import { useState, useEffect } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";

import type { RecommendationHistory } from "@/features/abstraction/types";

import { getRecommendationHistory } from "@/features/abstraction/api";

import AnalysisResult from "@/features/abstraction/AnalysisResult";

export default function RecommendationHistoryDetailPage() {
    const { id } = useParams<{ id: string}>();

    const [history, setHistory] = useState<RecommendationHistory | null>(null);

    const [isLoading, setIsLoading] = useState(true);

    const [error, setError] = useState("");

    const [refreshKey, setRefreshKey] = useState(0);

    useEffect (() => {
        let cancelled = false;

        const loadHistory = async () => {
            try {
                const data =await getRecommendationHistory(id);

                if(cancelled) return;

                setHistory(data);
                setError("");
            }catch (err) {
                if (cancelled) return;

                setHistory(null);

                setError(
                    err instanceof Error
                        ? err.message
                        : "推薦履歴の取得に失敗しました。"
                );
            } finally {
                if(!cancelled) {
                    setIsLoading(false);
                }
            }
        };

        void loadHistory();

        return () => {
            cancelled = true;
        };
    }, [id, refreshKey]);

    const handleRefresh = () => {
        if (isLoading) return;

        setError("");
        setIsLoading(true);
        setRefreshKey((prev) => prev + 1);
    };

    return (
        <div className="mx-auto max-w-3xl space-y-6">
            <Link
                href="/abstraction/history"
                className="inline-flex rounded-lg border border-zinc-300 px-4 py-2 text-sm hover:bg-zinc-100 dark:border-zinc-600 dark:hover:bg-zinc-700"
            >
                ←推薦履歴に戻る
            </Link>

            <h1 className="text-2xl font-bold">
                過去の分析結果
            </h1>

            {isLoading ? (
                <p
                    role="status"
                    className="py-12 text-center text-sm text-zinc-500"
                >
                    分析結果を取得しています...
                </p>
            ): error ? (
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
            ) : history && history.id === id ? (
                <>
                    <div className="space-y-4 rounded-xl border border-zinc-200 bg-white p-5 dark:border-zinc-700 dark:bg-zinc-800">
                        <div>
                            <p className="text-sm text-zinc-500">
                                分析した趣味
                            </p>

                            <h2 className="break-all text-xl font-bold">
                                {history.interest_text}
                            </h2>
                        </div>

                        <div>
                            <p className="text-sm text-zinc-500">
                                好きな理由
                            </p>

                            <p className="whitespace-pre-wrap break-all">
                                {history.liked_aspects || "入力されていません。"}
                            </p>
                        </div>

                        <p className="text-xs text-zinc-500">
                            分析日時：
                            {new Date(history.created_at).toLocaleString("ja-JP")}
                        </p>
                    </div>

                    <AnalysisResult
                        key={history.id}
                        result={history}
                        historyId={history.id}
                    />
                </>
            ) : (
                <p role ="status">分析結果を取得しています...</p>
            )}
        </div>
    );
}