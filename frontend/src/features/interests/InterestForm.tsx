"use client";

import { useState, type SubmitEvent } from "react";

import type {
    InterestItem,
    InterestItemCreate,
} from "./types";

import { INTEREST_LIMITS } from "./validation";

type InterestFormProps = {
    mode: "create" | "edit";
    initialData?: InterestItem;
    isSubmitting: boolean;
    disabled?: boolean;
    onSubmit: (data: InterestItemCreate) => Promise<boolean>;
    onCancel?: () => void;
};

export default function InterestForm({
    mode,
    initialData,
    isSubmitting,
    disabled = false,
    onSubmit,
    onCancel,
}: InterestFormProps) {
    const [name, setName] = useState(
        initialData?.name ?? ""
    );

    const [category, setCategory] = useState(
        initialData?.category ?? ""
    );

    const [comment, setComment] = useState(
        initialData?.comment ?? ""
    );

    const isDisabled = disabled || isSubmitting;

    const handleSubmit = async (
        event: SubmitEvent<HTMLFormElement>
    ) => {
        event.preventDefault();

        if (isDisabled) return;

        const success = await onSubmit({
            name,
            category,
            comment,
        });

        if (success && mode === "create") {
            setName("");
            setCategory("");
            setComment("");
        }
    };

    return (
        <form
            onSubmit={handleSubmit}
            className="min-w-0 space-y-4 rounded-xl border border-zinc-200 bg-white p-4 sm:space-y-5 sm:p-6 dark:border-zinc-700 dark:bg-zinc-800"
        >
            <h2 className="text-lg font-bold sm:text-xl">
                {mode === "create"
                    ? "趣味を登録する"
                    : "趣味を編集する"}
            </h2>

            {/* 趣味名 */}
            <div className="space-y-2">
                <label className="block text-sm font-medium">
                    趣味名

                    <span className="ml-2 text-xs text-red-500">
                        必須
                    </span>

                    <input
                        type="text"
                        value={name}
                        onChange={(e) => setName(e.target.value)}
                        placeholder="例：プログラミング"
                        disabled={isDisabled}
                        required
                        className="mt-2 min-h-11 w-full rounded-lg border border-zinc-300 px-3 py-3 text-base sm:px-4 dark:border-zinc-600 dark:bg-zinc-900 disabled:opacity-50"
                    />
                </label>

                <p className="text-right text-xs text-zinc-500">
                    {Array.from(name).length} / {INTEREST_LIMITS.name}文字
                </p>
            </div>

            {/* カテゴリ */}
            <div className="space-y-2">
                <label className="block text-sm font-medium">
                    カテゴリ

                    <span className="ml-2 text-xs text-red-500">
                        必須
                    </span>

                    <input
                        type="text"
                        value={category}
                        onChange={(e) => setCategory(e.target.value)}
                        placeholder="例：IT・技術"
                        disabled={isDisabled}
                        required
                        className="mt-2 min-h-11 w-full rounded-lg border border-zinc-300 px-3 py-3 text-base sm:px-4 dark:border-zinc-600 dark:bg-zinc-900 disabled:opacity-50"
                    />
                </label>

                <p className="text-right text-xs text-zinc-500">
                    {Array.from(category).length} / {INTEREST_LIMITS.category}文字
                </p>
            </div>

            {/* 好きな理由 */}
            <div className="space-y-2">
                <label className="block text-sm font-medium">
                    好きな理由

                    <span className="ml-2 text-xs text-zinc-500">
                        任意
                    </span>

                    <textarea
                        value={comment}
                        onChange={(e) => setComment(e.target.value)}
                        placeholder="なぜこの趣味が好きなのか入力してください。"
                        disabled={isDisabled}
                        rows={5}
                        className="mt-2 w-full resize-y rounded-lg border border-zinc-300 px-3 py-3 text-base sm:px-4 dark:border-zinc-600 dark:bg-zinc-900 disabled:opacity-50"
                    />
                </label>

                <p className="text-right text-xs text-zinc-500">
                    {Array.from(comment).length} / {INTEREST_LIMITS.comment}文字
                </p>
            </div>

            {/* 操作ボタン */}
            <div className="flex flex-col-reverse gap-2 sm:flex-row sm:justify-end sm:gap-3">

                {mode === "edit" && onCancel && (
                    <button
                        type="button"
                        onClick={onCancel}
                        disabled={isSubmitting}
                        className="min-h-11 rounded-lg border border-zinc-300 px-5 py-2 text-sm hover:bg-zinc-100 dark:border-zinc-600 dark:hover:bg-zinc-700 disabled:opacity-50"
                    >
                        キャンセル
                    </button>
                )}

                <button
                    type="submit"
                    disabled={
                        isDisabled ||
                        !name.trim() ||
                        !category.trim() ||
                        Array.from(name.trim()).length >
                            INTEREST_LIMITS.name ||
                        Array.from(category.trim()).length >
                            INTEREST_LIMITS.category ||
                        Array.from(comment.trim()).length >
                            INTEREST_LIMITS.comment
                    }
                    className="min-h-11 rounded-lg bg-green-600 px-5 py-2 text-sm font-medium text-white hover:bg-green-700 disabled:cursor-not-allowed disabled:opacity-50"
                >
                    {isSubmitting
                        ? "処理中..."
                        : mode === "create"
                            ? "趣味を登録する"
                            : "変更を保存する"}
                </button>

            </div>
        </form>
    );
}