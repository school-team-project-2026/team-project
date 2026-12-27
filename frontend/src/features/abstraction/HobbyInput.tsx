"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";

import { createRecommendationHistory } from "./api";

export default function HobbyInput() {
    const router = useRouter();

    const [hobby, setHobby] = useState("");
    const [reason, setReason] = useState("");
    const [isLoading, setIsLoading] = useState(false);
    const [error, setError] = useState<string | null>(null);

    const handleAnalyze = async () => {
        if (!hobby.trim() || isLoading) return;

        if (hobby.length > 200 || reason.length > 1000) {
            setError("入力文字数の上限を超えています。");
            return;
        }

        setIsLoading(true);
        setError(null);

        try {
            const data = await createRecommendationHistory({
                interest_text: hobby.trim(),
                liked_aspects: reason.trim() || undefined,
            });

            router.push(
                `/abstraction/result?id=${encodeURIComponent(data.id)}`
            );
        } catch (error) {
            if (error instanceof Error) {
                setError(error.message);
            } else {
                setError("分析に失敗しました。");
            }
        } finally {
            setIsLoading(false);
        }
    };

    return (
        <section className="min-w-0 rounded-xl bg-white p-4 shadow-sm sm:p-6 dark:bg-zinc-800">

            <h2 className="mb-2 text-lg font-bold text-gray-900 sm:text-xl dark:text-zinc-100">
                あなたの「好き」を深掘りしよう
            </h2>

            <p className="mb-4 text-sm leading-relaxed text-gray-500 sm:mb-6 dark:text-zinc-400">
                趣味を入力してください。
                好きな理由を入力すると、よりあなたに合った趣味を推薦できます。
            </p>

            <div className="space-y-4 sm:space-y-5">

                {/* 趣味名 */}
                <div>
                    <label
                        htmlFor="hobby"
                        className="mb-2 block text-sm font-medium"
                    >
                        趣味の名前

                        <span className="ml-2 text-xs text-red-500">
                            (必須)
                        </span>
                    </label>

                    <input
                        id="hobby"
                        type="text"
                        value={hobby}
                        onChange={(e) => setHobby(e.target.value)}
                        maxLength={200}
                        disabled={isLoading}
                        placeholder="例：プログラミング"
                        className="min-h-11 w-full rounded-lg border border-gray-300 p-3 text-base dark:border-zinc-600 dark:bg-zinc-900 disabled:opacity-50"
                    />

                    <p className="mt-1 text-right text-xs text-zinc-500">
                        {hobby.length} / 200文字
                    </p>

                    {hobby.length >= 200 && (
                        <p className="mt-1 text-xs text-amber-600">
                            趣味は最大200文字まで入力できます。
                        </p>
                    )}
                </div>

                {/* 趣味が好きな理由 */}
                <div>
                    <label
                        htmlFor="reason"
                        className="mb-2 block text-sm font-medium"
                    >
                        その趣味が好きな理由

                        <span className="ml-2 text-xs text-zinc-500">
                            (任意)
                        </span>
                    </label>

                    <textarea
                        id="reason"
                        value={reason}
                        onChange={(e) => setReason(e.target.value)}
                        maxLength={1000}
                        disabled={isLoading}
                        placeholder="例：自分で問題を解決するのが楽しいから"
                        rows={4}
                        className="w-full resize-y rounded-lg border border-gray-300 p-3 text-base dark:border-zinc-600 dark:bg-zinc-900 disabled:opacity-50"
                    />

                    <p className="mt-1 text-right text-xs text-zinc-500">
                        {reason.length} / 1000文字
                    </p>

                    {reason.length >= 1000 && (
                        <p className="mt-1 text-xs text-amber-600">
                            好きな理由は最大1000文字まで入力できます。
                        </p>
                    )}
                </div>

                {/* 分析ボタン */}
                <button
                    type="button"
                    disabled={isLoading || !hobby.trim()}
                    onClick={handleAnalyze}
                    className="min-h-11 w-full rounded-lg bg-green-700 px-6 py-3 font-medium text-white hover:bg-green-800 sm:w-auto disabled:cursor-not-allowed disabled:opacity-50"
                >
                    {isLoading ? "分析中..." : "趣味を分析する"}
                </button>

                {/* エラー表示 */}
                {error && (
                    <p
                        role="alert"
                        className="mt-2 text-sm text-red-500 [overflow-wrap:anywhere]"
                    >
                        {error}
                    </p>
                )}
            </div>
        </section>
    );
}