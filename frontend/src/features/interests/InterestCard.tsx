"use client";

import type { InterestItem } from "./types";

type InterestCardProps = {
    item: InterestItem;
    disabled?: boolean;
    onEdit: (item: InterestItem) => void;
    onDelete: (id: number) => void;
};

export default function InterestCard({
    item,
    disabled = false,
    onEdit,
    onDelete,
}: InterestCardProps) {
    const createdAt = new Date(
        item.created_at
    ).toLocaleDateString("ja-JP");

    return (
        <article className="min-w-0 space-y-4 rounded-xl border border-zinc-200 bg-white p-3 sm:p-5 dark:border-zinc-700 dark:bg-zinc-800">

            {/* カテゴリ・登録日 */}
            <div className="flex flex-wrap items-center justify-between gap-2">

                <span className="max-w-full rounded-full bg-green-100 px-3 py-1 text-xs font-medium text-green-700 [overflow-wrap:anywhere] dark:bg-green-950 dark:text-green-300">
                    {item.category}
                </span>

                <span className="text-xs text-zinc-500">
                    登録日：{createdAt}
                </span>
            </div>

            {/* 趣味名 */}
            <h3 className="text-base font-bold [overflow-wrap:anywhere] sm:text-lg">
                {item.name}
            </h3>

            {/* 好きな理由 */}
            <div className="space-y-1">
                <p className="text-xs text-zinc-500">
                    好きな理由
                </p>

                <p className="whitespace-pre-wrap text-sm leading-relaxed text-zinc-700 [overflow-wrap:anywhere] dark:text-zinc-300">
                    {item.comment ||
                        "まだ登録されていません。"}
                </p>
            </div>

            {/* 操作ボタン */}
            <div className="grid grid-cols-2 gap-2 border-t border-zinc-200 pt-3 sm:flex sm:justify-end dark:border-zinc-700">

                <button
                    type="button"
                    onClick={() => onEdit(item)}
                    disabled={disabled}
                    className="min-h-11 rounded-lg border border-zinc-300 px-4 py-2 text-sm hover:bg-zinc-100 dark:border-zinc-600 dark:hover:bg-zinc-700 disabled:cursor-not-allowed disabled:opacity-50"
                >
                    編集
                </button>

                <button
                    type="button"
                    onClick={() => onDelete(item.id)}
                    disabled={disabled}
                    className="min-h-11 rounded-lg border border-red-300 px-4 py-2 text-sm text-red-600 hover:bg-red-50 dark:border-red-900 dark:text-red-400 dark:hover:bg-red-950 disabled:cursor-not-allowed disabled:opacity-50"
                >
                    削除
                </button>

            </div>
        </article>
    );
}