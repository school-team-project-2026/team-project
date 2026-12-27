"use client";

import { useState } from "react";
import Link from "next/link";

import type { RecommendationResponse } from "./types";

import RecommendationShareForm from "./RecommendationShareForm";

type AnalysisResultProps = {
    result: RecommendationResponse;
    historyId?: string;
};

export default function AnalysisResult({
    result,
    historyId,
}: AnalysisResultProps) {
    const { analysis, recommendations } = result;

    const [selectedCandidateId, setSelectedCandidateId] =
        useState<number | null>(null);

    const [shareMessage, setShareMessage] = useState("");

    // 共有フォームを開く
    const handleOpenShare = (candidateId: number) => {
        setShareMessage("");
        setSelectedCandidateId(candidateId);
    };

    // 共有フォームを閉じる
    const handleCancelShare = () => {
        setSelectedCandidateId(null);
    };

    // 共有成功
    const handleShareSuccess = () => {
        setSelectedCandidateId(null);
        setShareMessage("推薦結果をSNSに共有しました。");
    };

    return (
        <section className="min-w-0 rounded-xl bg-white p-4 shadow-sm sm:p-6 dark:bg-zinc-800">

            <h2 className="mb-4 text-lg font-bold text-gray-900 sm:text-xl dark:text-zinc-100">
                分析結果
            </h2>

            <p className="mb-4 whitespace-pre-wrap text-sm leading-relaxed text-gray-600 [overflow-wrap:anywhere] dark:text-zinc-300">
                {analysis.summary}
            </p>

            {/* 抽出された特徴 */}
            <div className="rounded-lg bg-green-50 p-3 sm:p-4 dark:bg-green-950">
                <h3 className="mb-3 font-bold text-green-800 dark:text-green-300">
                    抽出された特徴
                </h3>

                <div className="flex min-w-0 flex-wrap gap-2">
                    {analysis.features.map((feature, index) => (
                        <span
                            key={index}
                            className="max-w-full rounded-full bg-green-100 px-3 py-1 text-sm text-green-800 [overflow-wrap:anywhere] dark:bg-green-900 dark:text-green-200"
                        >
                            {feature}
                        </span>
                    ))}
                </div>
            </div>

            {/* おすすめの趣味 */}
            <div className="mt-6 min-w-0">

                <h2 className="mb-4 text-xl font-bold tracking-tight text-zinc-900 sm:text-2xl dark:text-zinc-100">
                    おすすめの趣味
                </h2>

                {/* 共有成功メッセージ */}
                {shareMessage && (
                    <div
                        role="status"
                        className="mb-4 space-y-2 rounded-lg border border-green-200 bg-green-50 p-3 text-sm text-green-700 dark:border-green-900 dark:bg-green-950 dark:text-green-300"
                    >
                        <p>{shareMessage}</p>

                        <Link
                            href="/sns"
                            className="inline-flex min-h-11 items-center font-medium underline"
                        >
                            SNSを見る
                        </Link>
                    </div>
                )}

                {!historyId && recommendations.length > 0 && (
                    <p className="mb-4 text-sm text-zinc-500">
                        推薦履歴が保存されていないため、この結果は共有できません。
                    </p>
                )}

                <div className="space-y-3">
                    {recommendations.length === 0 ? (
                        <p className="rounded-lg bg-gray-50 p-4 text-sm text-gray-500 dark:bg-zinc-900">
                            条件に合う趣味が見つかりませんでした。
                            入力内容を変更して、もう一度お試しください。
                        </p>
                    ) : (
                        recommendations.map((recommendation) => (
                            <div
                                key={recommendation.candidate_id}
                                className="min-w-0 space-y-3 rounded-xl border border-gray-200 bg-white p-3 shadow-sm sm:p-5 dark:border-zinc-700 dark:bg-zinc-900"
                            >
                                <h4 className="text-lg font-bold tracking-tight text-gray-900 [overflow-wrap:anywhere] sm:text-xl dark:text-zinc-100">
                                    {recommendation.name}
                                </h4>

                                <p className="text-xs font-medium text-gray-500 [overflow-wrap:anywhere] dark:text-zinc-400">
                                    {recommendation.domain}
                                </p>

                                <p className="whitespace-pre-wrap text-sm leading-relaxed text-gray-600 [overflow-wrap:anywhere] dark:text-zinc-300">
                                    {recommendation.reason}
                                </p>

                                {/* 操作ボタン */}
                                <div className="flex flex-col gap-2 sm:flex-row sm:flex-wrap sm:items-center sm:justify-end">

                                    <Link
                                        href={`/search?query=${encodeURIComponent(
                                            recommendation.name
                                        )}`}
                                        className="inline-flex min-h-11 items-center justify-center rounded-lg border border-zinc-300 px-3 py-2 text-sm text-zinc-500 transition-colors hover:bg-zinc-100 hover:text-indigo-600 dark:border-zinc-600 dark:text-zinc-400 dark:hover:bg-zinc-800"
                                    >
                                        関連する投稿を見る →
                                    </Link>

                                    {historyId && (
                                        <button
                                            type="button"
                                            onClick={() =>
                                                handleOpenShare(
                                                    recommendation.candidate_id
                                                )
                                            }
                                            disabled={selectedCandidateId !== null}
                                            aria-expanded={
                                                selectedCandidateId ===
                                                recommendation.candidate_id
                                            }
                                            className="min-h-11 rounded-lg bg-green-600 px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-green-700 disabled:cursor-not-allowed disabled:opacity-50"
                                        >
                                            SNSに共有
                                        </button>
                                    )}
                                </div>

                                {/* 推薦共有フォーム */}
                                {historyId &&
                                    selectedCandidateId ===
                                        recommendation.candidate_id && (
                                        <RecommendationShareForm
                                            key={recommendation.candidate_id}
                                            historyId={historyId}
                                            recommendation={recommendation}
                                            onCancel={handleCancelShare}
                                            onSuccess={handleShareSuccess}
                                        />
                                    )}
                            </div>
                        ))
                    )}
                </div>
            </div>
        </section>
    );
}