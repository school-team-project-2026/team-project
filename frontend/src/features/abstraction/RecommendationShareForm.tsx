"use client";

import {
    useState,
    useId,
    type FormEvent,
} from "react";

import type { Recommendation } from "./types";

import { usePosts } from "@/features/posts/PostProvider";

import {
    POST_CONTENT_MAX_LENGTH,
    validatePostContent,
} from "@/features/posts/validation";

type RecommendationShareFormProps = {
    historyId: string;
    recommendation: Recommendation;
    onCancel: () => void;
    onSuccess: () => void;
};

export default function RecommendationShareForm({
    historyId,
    recommendation,
    onCancel,
    onSuccess,
}: RecommendationShareFormProps) {
    const [content, setContent] = useState("");
    const [error, setError] = useState("");
    const [isSubmitting, setIsSubmitting] = useState(false);

    const contentId = useId();

    const {
        shareRecommendation,
        isLoading,
        isCreating,
        isDeleting,
        isUpdating,
        isLoadingMore,
        isLiking,
        isFiltering,
        isRefreshing,
    } = usePosts();

    // 通信中の操作制限
    const isDisabled =
        isSubmitting ||
        isLoading ||
        isCreating ||
        isDeleting ||
        isUpdating ||
        isLoadingMore ||
        isLiking ||
        isFiltering ||
        isRefreshing;

    // 推薦結果の共有処理
    const handleSubmit = async (
        event: FormEvent<HTMLFormElement>
    ) => {
        event.preventDefault();

        if (isDisabled) return;

        setError("");

        const trimmedContent = content.trim();

        const validationError =
            validatePostContent(trimmedContent);

        if (validationError) {
            setError(validationError);
            return;
        }

        setIsSubmitting(true);

        try {
            await shareRecommendation({
                history_id: historyId,
                candidate_id: recommendation.candidate_id,
                content: trimmedContent,
            });
        } catch (err) {
            setError(
                err instanceof Error
                    ? err.message
                    : "推薦結果の共有に失敗しました。"
            );

            return;
        } finally {
            setIsSubmitting(false);
        }

        onSuccess();
    };

    return (
        <form
            onSubmit={handleSubmit}
            className="min-w-0 space-y-4 rounded-xl border border-zinc-200 bg-white p-3 sm:space-y-5 sm:p-5 dark:border-zinc-700 dark:bg-zinc-800"
        >
            <h3 className="text-base font-bold sm:text-lg">
                推薦結果をSNSに共有
            </h3>

            {/* 共有する推薦情報 */}
            <div className="space-y-2 rounded-lg border border-green-200 bg-green-50 p-3 sm:p-4 dark:border-green-900 dark:bg-green-950">

                <p className="text-xs font-medium text-green-700 dark:text-green-400">
                    共有する趣味
                </p>

                <h4 className="text-base font-bold [overflow-wrap:anywhere] sm:text-lg">
                    {recommendation.name}
                </h4>

                <p className="text-sm text-zinc-600 [overflow-wrap:anywhere] dark:text-zinc-400">
                    {recommendation.domain}
                </p>
            </div>

            {/* 投稿本文 */}
            <div className="space-y-2">
                <label
                    htmlFor={contentId}
                    className="block text-sm font-medium"
                >
                    投稿内容
                </label>

                <textarea
                    id={contentId}
                    value={content}
                    onChange={(event) =>
                        setContent(event.target.value)
                    }
                    placeholder="おすすめされた趣味について投稿してみましょう。"
                    maxLength={POST_CONTENT_MAX_LENGTH}
                    rows={4}
                    required
                    disabled={isDisabled}
                    className="w-full resize-y rounded-lg border border-zinc-300 px-3 py-3 text-base sm:px-4 dark:border-zinc-600 dark:bg-zinc-900 disabled:opacity-50"
                />

                <p className="text-right text-xs text-zinc-500">
                    {content.length} / {POST_CONTENT_MAX_LENGTH}文字
                </p>
            </div>

            {/* 共有範囲 */}
            <p className="text-xs leading-relaxed text-zinc-500 dark:text-zinc-400">
                推薦された趣味名・カテゴリ・入力した投稿内容が
                SNSに共有されます。
                元の分析内容や好きな理由は自動的には共有されません。
            </p>

            {/* エラーメッセージ */}
            {error && (
                <div
                    role="alert"
                    className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-600 [overflow-wrap:anywhere] dark:border-red-900 dark:bg-red-950 dark:text-red-400"
                >
                    {error}
                </div>
            )}

            {/* 操作ボタン */}
            <div className="flex flex-col-reverse gap-2 sm:flex-row sm:flex-wrap sm:justify-end sm:gap-3">

                <button
                    type="button"
                    onClick={onCancel}
                    disabled={isSubmitting}
                    className="min-h-11 rounded-lg border border-zinc-300 px-4 py-2 text-sm hover:bg-zinc-100 dark:border-zinc-600 dark:hover:bg-zinc-700 disabled:opacity-50"
                >
                    キャンセル
                </button>

                <button
                    type="submit"
                    disabled={
                        isDisabled ||
                        !content.trim()
                    }
                    className="min-h-11 rounded-lg bg-green-600 px-4 py-2 text-sm font-medium text-white hover:bg-green-700 disabled:cursor-not-allowed disabled:opacity-50"
                >
                    {isSubmitting
                        ? "共有中..."
                        : "SNSに投稿する"}
                </button>
            </div>
        </form>
    );
}