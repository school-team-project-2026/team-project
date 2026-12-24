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

    const [shareMessage, setShareMessage] =
        useState("");

    // 共有フォームを開く
    const handleOpenShare = (
        candidateId: number
    ) => {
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

        setShareMessage(
            "推薦結果をSNSに共有しました。"
        );
    };

    return (
        <section className="rounded-xl bg-white p-6 shadow-sm dark:bg-zinc-800">
            <h2 className="mb-4 text-xl font-bold text-gray-900 dark:text-zinc-100">
                分析結果
            </h2>

            <p className="mb-4 text-sm text-gray-600 dark:text-zinc-300">
                {analysis.summary}
            </p>

            <div className="rounded-lg bg-green-50 p-4 dark:bg-green-950">
                <h3 className="mb-3 font-bold text-green-800 dark:text-green-300">
                    抽出された特徴
                </h3>

                <div className="flex flex-wrap gap-2">
                    {analysis.features.map(
                        (feature, index) => (
                            <span
                                key={index}
                                className="rounded-full bg-green-100 px-3 py-1 text-sm text-green-800 dark:bg-green-900 dark:text-green-200"
                            >
                                {feature}
                            </span>
                        )
                    )}
                </div>

                <div className="mt-6">
                    <h2 className="mb-4 text-2xl font-bold tracking-tight text-zinc-900 dark:text-zinc-100">
                        おすすめの趣味
                    </h2>

                    {/* 共有成功メッセージ */}
                    {shareMessage && (
                        <div
                            role="status"
                            className="mb-4 space-y-2 rounded-lg border border-green-200 bg-green-50 p-4 text-sm text-green-700 dark:border-green-900 dark:bg-green-950 dark:text-green-300"
                        >
                            <p>{shareMessage}</p>

                            <Link
                                href="/sns"
                                className="font-medium underline"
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
                                入力内容を変更して、
                                もう一度お試しください。
                            </p>
                        ) : (
                            recommendations.map(
                                (recommendation) => (
                                    <div
                                        key={
                                            recommendation.candidate_id
                                        }
                                        className="space-y-3 rounded-xl border border-gray-200 bg-white p-5 shadow-sm dark:border-zinc-700 dark:bg-zinc-900"
                                    >
                                        <h4 className="text-xl font-bold tracking-tight text-gray-900 dark:text-zinc-100">
                                            {recommendation.name}
                                        </h4>

                                        <p className="text-xs font-medium text-gray-500 dark:text-zinc-400">
                                            {recommendation.domain}
                                        </p>

                                        <p className="text-sm leading-relaxed text-gray-600 dark:text-zinc-300">
                                            {recommendation.reason}
                                        </p>

                                        {/* 操作ボタン */}
                                        <div className="flex flex-wrap items-center justify-end gap-3">
                                            <Link
                                                href={`/search?query=${encodeURIComponent(
                                                    recommendation.name
                                                )}`}
                                                className="text-sm text-zinc-500 transition-colors hover:text-indigo-600 hover:underline dark:text-zinc-400"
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
                                                    disabled={
                                                        selectedCandidateId !== null
                                                    }
                                                    aria-expanded={
                                                        selectedCandidateId ===
                                                        recommendation.candidate_id
                                                    }
                                                    className="rounded-lg bg-green-600 px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-green-700 disabled:cursor-not-allowed disabled:opacity-50"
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
                                                    key={
                                                        recommendation.candidate_id
                                                    }
                                                    historyId={historyId}
                                                    recommendation={
                                                        recommendation
                                                    }
                                                    onCancel={
                                                        handleCancelShare
                                                    }
                                                    onSuccess={
                                                        handleShareSuccess
                                                    }
                                                />
                                            )}
                                    </div>
                                )
                            )
                        )}
                    </div>
                </div>
            </div>
        </section>
    );
}