"use client";

import { useState } from "react";

import SnsTimeline from "./SnsTimeline";
import PostForm from "../posts/PostForm";
import PostEditForm from "../posts/PostEditForm";

import { usePosts } from "@/features/posts/PostProvider";
import { usePostActions } from "@/features/posts/usePostActions";

import type { SortOption } from "@/features/posts/types";

import {
    getLikeCount,
    getHobbies,
    sortPosts,
    filterPostsByHobby,
} from "@/features/posts/utils";

export default function SnsFeed() {
    const [sortBy, setSortBy] = useState<SortOption>("newest");
    const [selectedHobby, setSelectedHobby] = useState("すべて");

    const {
        posts,
        likedPostIds,
        isLoading,
        isCreating,
        isUpdating,
        isLoadingMore,
        hasMore,
        error,
        addPost,
        toggleLike,
    } = usePosts();

    const {
        editingPost,
        isActionDisabled,
        deleteError,
        loadMoreError,
        handleDelete,
        handleEdit,
        handleSaveEdit,
        handleCancelEdit,
        handleLoadMore,
    } = usePostActions();

    // 趣味カテゴリの生成
    const hobbies = ["すべて", ...getHobbies(posts)];

    const activeHobby = hobbies.includes(selectedHobby)
        ? selectedHobby
        : "すべて";

    // 投稿の絞り込み
    const filteredPosts = filterPostsByHobby(
        posts,
        activeHobby
    );

    // 投稿の並べ替え
    const sortedPosts = sortPosts(
        filteredPosts.map((post) => ({
            ...post,
            likes: getLikeCount(post, likedPostIds),
        })),
        sortBy
    );

    return (
        <div className="space-y-6">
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

            {/* 並べ替え */}
            <div className="flex gap-2">
                <button
                    type="button"
                    onClick={() => setSortBy("newest")}
                    className={`rounded-lg px-4 py-2 text-sm ${
                        sortBy === "newest"
                            ? "bg-green-700 text-white"
                            : "bg-gray-100 text-gray-600"
                    }`}
                >
                    新着順
                </button>

                <button
                    type="button"
                    onClick={() => setSortBy("likes")}
                    className={`rounded-lg px-4 py-2 text-sm ${
                        sortBy === "likes"
                            ? "bg-green-700 text-white"
                            : "bg-gray-100 text-gray-600"
                    }`}
                >
                    人気順
                </button>
            </div>

            {/* 趣味による絞り込み */}
            <div className="flex flex-wrap gap-2">
                {hobbies.map((hobby) => (
                    <button
                        key={hobby}
                        type="button"
                        onClick={() => setSelectedHobby(hobby)}
                        className={`rounded-full px-4 py-2 text-sm ${
                            activeHobby === hobby
                                ? "bg-indigo-600 text-white"
                                : "bg-gray-100 text-gray-600 hover:bg-gray-200"
                        }`}
                    >
                        {hobby}
                    </button>
                ))}
            </div>

            {/* 削除エラー */}
            {deleteError && (
                <div
                    role="alert"
                    className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-600 dark:border-red-900 dark:bg-red-950 dark:text-red-400"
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
                    className="rounded-xl border border-red-200 bg-red-50 p-5 dark:border-red-900 dark:bg-red-950"
                >
                    <p className="text-sm text-red-600 dark:text-red-400">
                        {error}
                    </p>
                </div>
            ) : sortedPosts.length === 0 ? (
                <div className="rounded-xl border border-dashed border-zinc-300 p-10 text-center dark:border-zinc-600">
                    <h3 className="font-medium">
                        投稿がありません
                    </h3>

                    <p className="mt-2 text-sm text-zinc-500">
                        {posts.length === 0
                            ? "趣味について投稿してみましょう。"
                            : hasMore
                                ? "取得済みの投稿には一致するものがありません。さらに投稿を取得できます。"
                                : "選択した条件に一致する投稿がありません。"}
                    </p>
                </div>
            ) : (
                <SnsTimeline
                    posts={sortedPosts}
                    likedPostIds={likedPostIds}
                    onLike={toggleLike}
                    onDelete={handleDelete}
                    onEdit={handleEdit}
                    disabled={isActionDisabled}
                />
            )}

            {/* ページネーション */}
            {!isLoading && !error && (
                <div className="space-y-4 py-4 text-center">
                    {/* 追加取得エラー */}
                    {loadMoreError && (
                        <div
                            role="alert"
                            className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-600 dark:border-red-900 dark:bg-red-950 dark:text-red-400"
                        >
                            {loadMoreError}
                        </div>
                    )}

                    {/* もっと見るボタン */}
                    {hasMore ? (
                        <button
                            type="button"
                            onClick={handleLoadMore}
                            disabled={isActionDisabled}
                            className="rounded-lg border border-zinc-300 px-8 py-3 text-sm font-medium transition-colors hover:bg-zinc-100 dark:border-zinc-600 dark:hover:bg-zinc-800 disabled:cursor-not-allowed disabled:opacity-50"
                        >
                            {isLoadingMore
                                ? "投稿を取得しています..."
                                : loadMoreError
                                    ? "再試行する"
                                    : "もっと見る"}
                        </button>
                    ) : posts.length > 0 ? (
                        <p className="text-sm text-zinc-400">
                            これ以上の投稿はありません
                        </p>
                    ) : null}

                    {/* 取得済み件数 */}
                    {posts.length > 0 && (
                        <p className="text-xs text-zinc-500">
                            {posts.length}件の投稿を取得済み
                            {activeHobby !== "すべて" &&
                                `（${sortedPosts.length}件表示）`}
                        </p>
                    )}
                </div>
            )}
        </div>
    );
}