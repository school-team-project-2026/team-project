"use client";

import { useState } from "react";

import type { Post, PostUpdate } from "./types";

import {
    HOBBY_LABEL_MAX_LENGTH,
    POST_CONTENT_MAX_LENGTH,
    validatePost,
} from "./validation";

type PostEditFormProps = {
    post: Post;
    isUpdating: boolean;
    onSave: (id: string, data: PostUpdate) => Promise<void>;
    onCancel: () => void;
};

export default function PostEditForm({
    post,
    isUpdating,
    onSave,
    onCancel,
}: PostEditFormProps) {
    const [hobby, setHobby] = useState(post.hobby_label);
    const [content, setContent] = useState(post.content);
    const [error, setError] = useState<string | null>(null);

    const hasChanges =
        hobby.trim() !== post.hobby_label ||
        content.trim() !== post.content;

    const handleSave = async () => {
        if (isUpdating || !hasChanges) return;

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

        const updateData: PostUpdate = {};

        if (trimmedHobby !== post.hobby_label) {
            updateData.hobby_label = trimmedHobby;
        }

        if (trimmedContent !== post.content) {
            updateData.content = trimmedContent;
        }

        try {
            await onSave(post.id, updateData);
        } catch (err) {
            setError(
                err instanceof Error
                    ? err.message
                    : "投稿の編集に失敗しました。"
            );
        }
    };

    return (
        <section className="min-w-0 space-y-4 rounded-xl border border-zinc-200 bg-white p-3 sm:p-5 dark:border-zinc-700 dark:bg-zinc-800">
            <h2 className="text-base font-bold sm:text-lg">
                投稿を編集する
            </h2>

            {/* 趣味ラベル */}
            <div className="space-y-2">
                <label
                    htmlFor="edit-hobby"
                    className="block text-sm font-medium"
                >
                    趣味の名前
                </label>

                <input
                    id="edit-hobby"
                    type="text"
                    value={hobby}
                    onChange={(e) => setHobby(e.target.value)}
                    maxLength={HOBBY_LABEL_MAX_LENGTH}
                    disabled={isUpdating}
                    className="min-h-11 w-full rounded-lg border border-zinc-300 bg-transparent p-3 text-base dark:border-zinc-600 disabled:opacity-50"
                />

                <p className="text-right text-xs text-zinc-500">
                    {hobby.length} / {HOBBY_LABEL_MAX_LENGTH}文字
                </p>
            </div>

            {/* 投稿本文 */}
            <div className="space-y-2">
                <label
                    htmlFor="edit-content"
                    className="block text-sm font-medium"
                >
                    投稿本文
                </label>

                <textarea
                    id="edit-content"
                    value={content}
                    onChange={(e) => setContent(e.target.value)}
                    maxLength={POST_CONTENT_MAX_LENGTH}
                    disabled={isUpdating}
                    rows={4}
                    className="w-full resize-y rounded-lg border border-zinc-300 bg-transparent p-3 text-base dark:border-zinc-600 disabled:opacity-50"
                />

                <p className="text-right text-xs text-zinc-500">
                    {content.length} / {POST_CONTENT_MAX_LENGTH}文字
                </p>
            </div>

            {/* エラー表示 */}
            {error && (
                <p
                    role="alert"
                    className="text-sm text-red-500 [overflow-wrap:anywhere]"
                >
                    {error}
                </p>
            )}

            {/* 操作ボタン */}
            <div className="grid grid-cols-2 gap-2 sm:flex sm:justify-end sm:gap-3">
                <button
                    type="button"
                    onClick={onCancel}
                    disabled={isUpdating}
                    className="min-h-11 rounded-lg border border-zinc-300 px-3 py-2 text-sm hover:bg-zinc-100 sm:px-4 dark:border-zinc-600 dark:hover:bg-zinc-700 disabled:cursor-not-allowed disabled:opacity-50"
                >
                    キャンセル
                </button>

                <button
                    type="button"
                    onClick={handleSave}
                    disabled={
                        isUpdating ||
                        !hasChanges ||
                        !hobby.trim() ||
                        !content.trim()
                    }
                    className="min-h-11 rounded-lg bg-green-700 px-3 py-2 text-sm font-medium text-white hover:bg-green-800 sm:px-6 disabled:cursor-not-allowed disabled:opacity-50"
                >
                    {isUpdating ? "保存中..." : "変更を保存"}
                </button>
            </div>
        </section>
    );
}