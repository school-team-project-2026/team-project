"use client";

import { useState } from "react";

import {
    HOBBY_LABEL_MAX_LENGTH,
    POST_CONTENT_MAX_LENGTH,
    validatePost,
} from "./validation";

type PostFormProps = {
    onPost: (hobby: string, content: string) => Promise<void>;
    disabled?: boolean;
    isCreating?: boolean;
};

export default function PostForm({
    onPost,
    disabled = false,
    isCreating = false,
}: PostFormProps) {
    const [hobby, setHobby] = useState("");
    const [content, setContent] = useState("");
    const [error, setError] = useState<string | null>(null);

    const isDisabled = disabled || isCreating;

    const handleSubmit = async () => {
        if (isDisabled) return;

        setError(null);

        const trimmedHobby = hobby.trim();
        const trimmedContent = content.trim();

        const validationError = validatePost(
            trimmedHobby,
            trimmedContent
        );

        if (validationError) {
            setError(validationError);
            return;
        }

        try {
            await onPost(trimmedHobby, trimmedContent);

            setHobby("");
            setContent("");
        } catch (err) {
            setError(
                err instanceof Error
                    ? err.message
                    : "投稿に失敗しました。"
            );
        }
    };

    return (
        <section className="min-w-0 rounded-xl border border-gray-200 bg-white p-3 shadow-sm sm:p-5">
            <h2 className="mb-4 text-base font-semibold text-gray-900 sm:text-lg">
                匿名で投稿する
            </h2>

            <div className="space-y-4">
                <input
                    type="text"
                    value={hobby}
                    disabled={isDisabled}
                    onChange={(e) => setHobby(e.target.value)}
                    placeholder="趣味の名前"
                    aria-label="趣味の名前"
                    maxLength={HOBBY_LABEL_MAX_LENGTH}
                    className="min-h-11 w-full rounded-lg border border-gray-300 p-3 text-base text-gray-900 disabled:opacity-50"
                />

                <textarea
                    value={content}
                    disabled={isDisabled}
                    onChange={(e) => setContent(e.target.value)}
                    placeholder="あなたの趣味について共有しよう"
                    aria-label="投稿本文"
                    maxLength={POST_CONTENT_MAX_LENGTH}
                    rows={4}
                    className="w-full resize-y rounded-lg border border-gray-300 p-3 text-base text-gray-900 disabled:opacity-50"
                />

                <div className="flex flex-wrap items-center justify-between gap-3">
                    <span className="text-xs text-gray-500">
                        {content.length} / {POST_CONTENT_MAX_LENGTH}文字
                    </span>

                    <button
                        type="button"
                        disabled={
                            isDisabled ||
                            !hobby.trim() ||
                            !content.trim()
                        }
                        onClick={handleSubmit}
                        className="min-h-11 rounded-lg bg-green-700 px-6 py-2 font-medium text-white hover:bg-green-800 disabled:cursor-not-allowed disabled:opacity-50"
                    >
                        {isCreating ? "投稿中..." : "投稿する"}
                    </button>
                </div>

                {error && (
                    <p
                        role="alert"
                        className="text-sm text-red-500 [overflow-wrap:anywhere]"
                    >
                        {error}
                    </p>
                )}
            </div>
        </section>
    );
}