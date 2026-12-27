"use client";

import { useState, useEffect } from "react";
import Link from "next/link";

import type { RecommendationHistory } from "./types";
import { getRecommendationHistories } from "./api";

const RECENT_HISTORY_LIMIT = 5;

export default function RecentRecommendationHistory() {
    const [histories, setHistories] = useState<RecommendationHistory[]>([]);

    const [isLoading, setIsLoading] = useState(true);

    const [error, setError] = useState("");

    useEffect(() => {
        let cancelled = false;

        const loadHistories = async () => {
            try {
                const data = await getRecommendationHistories(
                    RECENT_HISTORY_LIMIT,
                    0
                );

                if (cancelled) return;

                setHistories(data);
            } catch (err) {
                if (cancelled) return;

                setError(
                    err instanceof Error
                        ?err.message
                        : "推薦履歴の取得に失敗しました。"
                );
            } finally {
                if (!cancelled) {
                    setIsLoading(false);
                }
            }
        };

        void loadHistories();

        return () => {
            cancelled = true;
        };
    }, []);

    return (
        <section className="space-y-4 rounded-xl border border-zinc-200 bg-white p-5 dark:border-zinc-700 dark:bg-zinc-800">
            <div className="flex items-center justify-between gap-3">
                <h2 className="text-lg font-bold">
                    最近の分析履歴
                </h2>

                <Link
                    href="/abstraction/history"
                    className="shrink-0 text-sm font-medium text-green-600 hover:underline dark:text-green-400"
                >
                    すべて見る
                </Link>
            </div>

            {isLoading ?(
                <p role="status" className="text-sm text-zinc-500">
                    推薦履歴を取得しています...
                </p>
            ) : error ? (
                <p role="alert" className="text-sm text-red-500">
                    {error}
                </p>
            ) : histories.length === 0 ? (
                <p className="text-sm text-zinc-500">
                    まだ分析履歴がありません。
                </p>
            ) : (
                <div className="divide-y divide-zinc-200 dark:divide-zinc-700">
                    {histories.map((history) => (
                        <Link
                            key={history.id}
                            href={`/abstraction/history/${encodeURIComponent(history.id)}`}
                            className="flex items-center justify-between gap-3 rounded-lg px-3 py-4 transition hover:bg-zinc-100 dark:hover:bg-zinc-700"
                        >
                            <span className="min-w-0 truncate text-sm font-medium">
                                {history.interest_text}
                            </span>

                            <span className="shrink-0 text-xs text-zinc-500">
                                {new Date(history.created_at).toLocaleDateString("ja-JP")}
                                {"→"}
                            </span>
                        </Link>
                    ))}
                </div>
            )}
        </section>
    )
} 