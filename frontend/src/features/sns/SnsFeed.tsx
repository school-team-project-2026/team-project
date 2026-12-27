"use client";

import { useState } from "react";

import SnsTimeline from "./SnsTimeline";
import PostForm from "../posts/PostForm";
import PostEditForm from "../posts/PostEditForm";

import { usePosts } from "@/features/posts/PostProvider";
import { usePostActions } from "@/features/posts/usePostActions";

import type { SortOption } from "@/features/posts/types";

import LikeFeedback from "@/features/posts/LikeFeedback";

import {
    getHobbies,
    sortPosts,
} from "@/features/posts/utils";

export default function SnsFeed() {
    const [sortBy, setSortBy] =
        useState<SortOption>("newest");

    const [hobbyQuery, setHobbyQuery] =
        useState("");

    const {
        posts,
        feedPosts,
        feedHobby,
        feedHasMore,
        isFiltering,
        filterError,
        isLoading,
        isCreating,
        isUpdating,
        isLoadingMore,
        error,
        addPost,
        toggleLike,
        setFeedHobby,
    } = usePosts();

    const {
        editingPost,
        isActionDisabled,
        isRefreshDisabled,
        isRefreshing,
        refreshError,
        deleteError,
        loadMoreError,
        handleDelete,
        handleEdit,
        handleSaveEdit,
        handleCancelEdit,
        handleLoadMore,
        clearLoadMoreError,
        handleRefresh,
    } = usePostActions("feed");

    // 趣味カテゴリの生成
    const hobbies = Array.from(
        new Set([
            ...getHobbies(posts),
            ...getHobbies(feedPosts),
            ...(feedHobby ? [feedHobby] : []),
        ])
    );

    // 投稿の並べ替え
    const sortedPosts = sortPosts(
        feedPosts,
        sortBy
    );

    // 趣味別フィードの切り替え
    const handleSelectHobby = async (
        hobby: string | null
    ): Promise<void> => {
        if (isActionDisabled) return;

        clearLoadMoreError();

        await setFeedHobby(hobby);
    };

    return (
        <div className="min-w-0 space-y-4 sm:space-y-6">

            {/* 投稿フォーム */}
            <PostForm
                onPost={addPost}
                disabled={isActionDisabled}
                isCreating={isCreating}
            />

            {/* 投稿編集フォーム */}
            {editingPost && (
                <PostEditForm
                    key={editingPost.id}
                    post={editingPost}
                    isUpdating={isUpdating}
                    onSave={handleSaveEdit}
                    onCancel={handleCancelEdit}
                />
            )}

            {/* 並べ替え・再取得 */}
            <div className="flex flex-wrap items-center justify-between gap-3">

                <div className="flex flex-wrap gap-2">

                    <button
                        type="button"
                        onClick={() =>
                            setSortBy("newest")
                        }
                        aria-pressed={
                            sortBy === "newest"
                        }
                        className={`min-h-11 rounded-lg px-4 py-2 text-sm transition-colors ${
                            sortBy === "newest"
                                ? "bg-green-700 text-white"
                                : "bg-gray-100 text-gray-600"
                        }`}
                    >
                        新着順
                    </button>

                    <button
                        type="button"
                        onClick={() =>
                            setSortBy("likes")
                        }
                        aria-pressed={
                            sortBy === "likes"
                        }
                        className={`min-h-11 rounded-lg px-4 py-2 text-sm transition-colors ${
                            sortBy === "likes"
                                ? "bg-green-700 text-white"
                                : "bg-gray-100 text-gray-600"
                        }`}
                    >
                        人気順
                    </button>

                </div>

                {/* 最新投稿の再取得ボタン */}
                <button
                    type="button"
                    onClick={handleRefresh}
                    disabled={isRefreshDisabled}
                    className="min-h-11 rounded-lg border border-zinc-300 px-4 py-2 text-sm font-medium transition-colors hover:bg-zinc-100 dark:border-zinc-600 dark:hover:bg-zinc-800 disabled:cursor-not-allowed disabled:opacity-50"
                >
                    {isRefreshing
                        ? "更新中..."
                        : "最新の投稿を取得"}
                </button>

            </div>

            {/* 趣味名による絞り込み */}
            <form
                onSubmit={(event) => {
                    event.preventDefault();

                    if (!hobbyQuery.trim()) return;

                    void handleSelectHobby(
                        hobbyQuery.trim()
                    );
                }}
                className="flex w-full min-w-0 gap-2"
            >
                <input
                    type="text"
                    value={hobbyQuery}
                    onChange={(event) =>
                        setHobbyQuery(event.target.value)
                    }
                    placeholder="趣味名を入力"
                    aria-label="絞り込む趣味名"
                    maxLength={50}
                    disabled={isActionDisabled}
                    className="min-h-11 min-w-0 flex-1 rounded-lg border border-zinc-300 px-3 py-2 text-base dark:border-zinc-600 dark:bg-zinc-900"
                />

                <button
                    type="submit"
                    disabled={
                        isActionDisabled ||
                        !hobbyQuery.trim()
                    }
                    className="min-h-11 shrink-0 rounded-lg bg-indigo-600 px-4 py-2 text-sm text-white hover:bg-indigo-700 disabled:opacity-50"
                >
                    絞り込む
                </button>

            </form>

            {/* 趣味カテゴリ */}
            <div className="flex min-w-0 flex-wrap gap-2">

                <button
                    type="button"
                    onClick={() =>
                        void handleSelectHobby(null)
                    }
                    disabled={isActionDisabled}
                    aria-pressed={feedHobby === null}
                    className={`min-h-11 max-w-full rounded-full px-4 py-2 text-sm [overflow-wrap:anywhere] disabled:opacity-50 ${
                        feedHobby === null
                            ? "bg-indigo-600 text-white"
                            : "bg-gray-100 text-gray-600 hover:bg-gray-200"
                    }`}
                >
                    すべて
                </button>

                {hobbies.map((hobby) => (
                    <button
                        key={hobby}
                        type="button"
                        onClick={() =>
                            void handleSelectHobby(hobby)
                        }
                        disabled={isActionDisabled}
                        aria-pressed={feedHobby === hobby}
                        className={`min-h-11 max-w-full rounded-full px-4 py-2 text-sm [overflow-wrap:anywhere] disabled:opacity-50 ${
                            feedHobby === hobby
                                ? "bg-indigo-600 text-white"
                                : "bg-gray-100 text-gray-600 hover:bg-gray-200"
                        }`}
                    >
                        {hobby}
                    </button>
                ))}

            </div>

            {/* 絞り込み状態 */}
            {isFiltering && (
                <p
                    role="status"
                    className="text-sm text-zinc-500"
                >
                    趣味別の投稿を取得しています...
                </p>
            )}

            {/* 再取得状態 */}
            {isRefreshing && (
                <p
                    role="status"
                    className="text-sm text-zinc-500"
                >
                    最新の投稿を取得しています...
                </p>
            )}

            {/* 絞り込みエラー */}
            {filterError && (
                <div
                    role="alert"
                    className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-600 [overflow-wrap:anywhere] sm:p-4 dark:border-red-900 dark:bg-red-950 dark:text-red-400"
                >
                    {filterError}
                </div>
            )}

            {/* 再取得エラー */}
            {refreshError && (
                <div
                    role="alert"
                    className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-600 [overflow-wrap:anywhere] sm:p-4 dark:border-red-900 dark:bg-red-950 dark:text-red-400"
                >
                    {refreshError}
                </div>
            )}

            <LikeFeedback />

            {/* 削除エラー */}
            {deleteError && (
                <div
                    role="alert"
                    className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-600 [overflow-wrap:anywhere] sm:p-4 dark:border-red-900 dark:bg-red-950 dark:text-red-400"
                >
                    {deleteError}
                </div>
            )}

            {/* 投稿一覧 */}
            {isLoading ? (
                <p
                    role="status"
                    className="py-12 text-center text-sm text-zinc-500"
                >
                    投稿を取得しています...
                </p>
            ) : error ? (
                <div
                    role="alert"
                    className="rounded-xl border border-red-200 bg-red-50 p-3 sm:p-5 dark:border-red-900 dark:bg-red-950"
                >
                    <p className="text-sm text-red-600 [overflow-wrap:anywhere] dark:text-red-400">
                        {error}
                    </p>
                </div>
            ) : sortedPosts.length === 0 ? (
                <div className="rounded-xl border border-dashed border-zinc-300 px-4 py-8 text-center sm:p-10 dark:border-zinc-600">

                    <h3 className="font-medium">
                        投稿がありません
                    </h3>

                    <p className="mt-2 text-sm text-zinc-500">
                        {feedHobby
                            ? "選択した趣味に一致する投稿がありません。"
                            : "趣味について投稿してみましょう。"}
                    </p>

                </div>
            ) : (
                <SnsTimeline
                    posts={sortedPosts}
                    onLike={toggleLike}
                    onDelete={handleDelete}
                    onEdit={handleEdit}
                    disabled={isActionDisabled}
                />
            )}

            {/* ページネーション */}
            {!isLoading && !error && (
                <div className="space-y-4 py-4 text-center">

                    {loadMoreError && (
                        <div
                            role="alert"
                            className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-600 [overflow-wrap:anywhere] sm:p-4 dark:border-red-900 dark:bg-red-950 dark:text-red-400"
                        >
                            {loadMoreError}
                        </div>
                    )}

                    {feedHasMore ? (
                        <button
                            type="button"
                            onClick={handleLoadMore}
                            disabled={isActionDisabled}
                            className="min-h-11 w-full rounded-lg border border-zinc-300 px-4 py-3 text-sm font-medium transition-colors hover:bg-zinc-100 sm:w-auto sm:px-8 dark:border-zinc-600 dark:hover:bg-zinc-800 disabled:cursor-not-allowed disabled:opacity-50"
                        >
                            {isLoadingMore
                                ? "投稿を取得しています..."
                                : loadMoreError
                                    ? "再試行する"
                                    : "もっと見る"}
                        </button>
                    ) : feedPosts.length > 0 ? (
                        <p className="text-sm text-zinc-400">
                            これ以上の投稿はありません
                        </p>
                    ) : null}

                    {feedPosts.length > 0 && (
                        <p className="text-xs text-zinc-500">
                            {feedPosts.length}件の投稿を取得済み
                        </p>
                    )}

                </div>
            )}

        </div>
    );
}