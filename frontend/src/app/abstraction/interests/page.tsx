"use client";

import { useState } from "react";
import Link from "next/link";

import type {
    InterestItem,
    InterestItemCreate,
} from "@/features/interests/types";

import { useInterestItems } from "@/features/interests/useInterestItems";

import InterestForm from "@/features/interests/InterestForm";
import InterestCard from "@/features/interests/InterestCard";

export default function InterestManagementPage() {
    const {
        items,
        isLoading,
        isSubmitting,
        error,
        refreshItems,
        addItem,
        editItem,
        removeItem,
    } = useInterestItems();

    const [editingItemId, setEditingItemId] =
        useState<number | null>(null);

    // 編集対象の趣味
    const editingItem = items.find(
        (item) => item.id === editingItemId
    );

    // 通信中の操作制御
    const isBusy = isLoading || isSubmitting;

    const isActionDisabled =
        isBusy || !!editingItem;

    // 趣味の登録
    const handleCreate = async (
        data: InterestItemCreate
    ): Promise<boolean> => {
        if (isActionDisabled) return false;

        return await addItem(data);
    };

    // 編集対象の選択
    const handleEdit = (item: InterestItem) => {
        if (isActionDisabled) return;

        setEditingItemId(item.id);
    };

    // 趣味の編集
    const handleSaveEdit = async (
        data: InterestItemCreate
    ): Promise<boolean> => {
        if (isBusy || !editingItem) {
            return false;
        }

        const success = await editItem(
            editingItem.id,
            data
        );

        if (success) {
            setEditingItemId(null);
        }

        return success;
    };

    // 編集のキャンセル
    const handleCancelEdit = () => {
        if (isBusy) return;

        setEditingItemId(null);
    };

    // 趣味の削除
    const handleDelete = async (
        id: number
    ): Promise<void> => {
        if (isActionDisabled) return;

        const targetItem = items.find(
            (item) => item.id === id
        );

        if (!targetItem) return;

        const confirmed = window.confirm(
            `「${targetItem.name}」を削除しますか？`
        );

        if (!confirmed) return;

        await removeItem(id);
    };

    return (
        <div className="mx-auto w-full min-w-0 max-w-3xl space-y-4 sm:space-y-6">

            {/* 趣味分析画面に戻る */}
            <Link
                href="/abstraction"
                className="inline-flex min-h-11 items-center rounded-lg border border-zinc-300 px-4 py-2 text-sm hover:bg-zinc-100 dark:border-zinc-600 dark:hover:bg-zinc-700"
            >
                ← 趣味分析に戻る
            </Link>

            {/* ページタイトル */}
            <div>
                <h1 className="text-xl font-bold sm:text-2xl">
                    マイ趣味
                </h1>

                <p className="mt-2 text-sm leading-relaxed text-zinc-500">
                    自分の好きな趣味を登録・管理できます。
                </p>
            </div>

            {/* エラーメッセージ */}
            {error && (
                <div
                    role="alert"
                    className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-600 [overflow-wrap:anywhere] sm:p-4 dark:border-red-900 dark:bg-red-950 dark:text-red-400"
                >
                    {error}
                </div>
            )}

            {/* 趣味登録・編集フォーム */}
            {editingItem ? (
                <InterestForm
                    key={editingItem.id}
                    mode="edit"
                    initialData={editingItem}
                    isSubmitting={isSubmitting}
                    disabled={isLoading}
                    onSubmit={handleSaveEdit}
                    onCancel={handleCancelEdit}
                />
            ) : (
                <InterestForm
                    key="create"
                    mode="create"
                    isSubmitting={isSubmitting}
                    disabled={isLoading}
                    onSubmit={handleCreate}
                />
            )}

            {/* 趣味一覧 */}
            <section className="min-w-0 space-y-4">

                <div className="flex flex-wrap items-center justify-between gap-3">

                    <div>
                        <h2 className="text-lg font-bold sm:text-xl">
                            登録済みの趣味
                        </h2>

                        <p className="mt-1 text-sm text-zinc-500">
                            {items.length}件登録済み
                        </p>
                    </div>

                    <button
                        type="button"
                        onClick={() => void refreshItems()}
                        disabled={isActionDisabled}
                        className="min-h-11 rounded-lg border border-zinc-300 px-4 py-2 text-sm hover:bg-zinc-100 dark:border-zinc-600 dark:hover:bg-zinc-700 disabled:cursor-not-allowed disabled:opacity-50"
                    >
                        再取得
                    </button>
                </div>

                {/* ローディング */}
                {isLoading ? (
                    <p
                        role="status"
                        className="py-12 text-center text-sm text-zinc-500"
                    >
                        趣味を取得しています...
                    </p>
                ) : items.length === 0 ? (
                    !error && (
                        <div className="rounded-xl border border-dashed border-zinc-300 px-4 py-8 text-center sm:p-10 dark:border-zinc-600">

                            <h3 className="font-medium">
                                趣味が登録されていません
                            </h3>

                            <p className="mt-2 text-sm text-zinc-500">
                                まずは好きな趣味を登録してみましょう。
                            </p>
                        </div>
                    )
                ) : (
                    <div className="grid min-w-0 grid-cols-1 gap-3 lg:grid-cols-2 lg:gap-4">

                        {items.map((item) => (
                            <InterestCard
                                key={item.id}
                                item={item}
                                disabled={isActionDisabled}
                                onEdit={handleEdit}
                                onDelete={handleDelete}
                            />
                        ))}

                    </div>
                )}
            </section>
        </div>
    );
}