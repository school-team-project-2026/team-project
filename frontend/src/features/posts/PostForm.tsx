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

export default function PostForm({ onPost, disabled = false, isCreating = false,}: PostFormProps) {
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
        <section className="rounded-xl border border-gray-200 bg-white p-5 shadow-sm">

            <h2 className="mb-4 text-lg font-semibold text-gray-900">
                匿名で投稿する
            </h2>

            <div className="space-y-4">

                <input
                    type="text"
                    value={hobby}
                    disabled={isDisabled}
                    onChange={(e) => setHobby(e.target.value)}
                    placeholder="趣味の名前"
                    maxLength={HOBBY_LABEL_MAX_LENGTH}
                    className="w-full rounded-lg border border-gray-300 p-3 text-gray-900"
                />

                <textarea 
                    value={content}
                    disabled={isDisabled}
                    onChange={(e) => setContent(e.target.value)}
                    placeholder="あなたの趣味について共有しよう"
                    maxLength={POST_CONTENT_MAX_LENGTH}
                    rows={4}
                    className="w-full resize-none rounded-lg border border-gray-300 p-3 text-gray-900"
                />

                <div className="flex items-center justify-between">
                    
                    <span className="text-xs text-gray-500">
                        {content.length} / {POST_CONTENT_MAX_LENGTH}文字
                    </span>

                    <button
                        type="button"
                        disabled={disabled || !hobby.trim() || !content.trim()}
                        onClick={handleSubmit}
                        className="rounded-lg bg-green-700 px-6 py-2 font-medium text-white hover:bg-green-800 disabled:cursor-not-allowed disabled:opacity-50"
                    >
                        {isCreating ? "登校中..." : "投稿する"}
                    </button>
                </div>

                {error && (
                    <p
                        role="alert"
                        className="text-sm text-red-500"
                    >
                        {error}
                    </p>
                )}
            </div>
        </section>
    )
}