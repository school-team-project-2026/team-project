"use client";

import Link from "next/link";

import PostCard from "@/components/post/PostCard";

import { usePosts } from "@/features/posts/PostProvider";
import { usePostActions } from "@/features/posts/usePostActions";
import { sortPosts } from "@/features/posts/utils";

import LikeFeedback from "@/features/posts/LikeFeedback";

export default function HomeTimeline() {
    const {
        posts,
        isLoading,
        error,
        toggleLike,
    } = usePosts();

    const {
        isActionDisabled,
        isRefreshDisabled,
        isRefreshing,
        refreshError,
        handleRefresh,
    } = usePostActions();

    // 新着順に並べ替え
    const sortedPosts = sortPosts(
        posts,
        "newest"
    );

    return (
        <div className="space-y-4">

            {/* 最新投稿の再取得 */}
            <div className="flex flex-wrap items-center justify-between gap-3">
                <Link
                    href="/sns"
                    className="text-sm font-medium text-green-600 hover:underline dark:text-green-400"
                >
                    SNSを見る →
                </Link>

                <button
                    type="button"
                    onClick={handleRefresh}
                    disabled={isRefreshDisabled}
                    className="rounded-lg border border-zinc-300 px-4 py-2 text-sm font-medium hover:bg-zinc-100 dark:border-zinc-600 dark:hover:bg-zinc-800 disabled:cursor-not-allowed disabled:opacity-50"
                >
                    {isRefreshing
                        ? "更新中..."
                        : "最新の投稿を取得"}
                </button>
            </div>

            <LikeFeedback />

            {/* 再取得エラー */}
            {refreshError && (
                <div
                    role="alert"
                    className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-600 dark:border-red-900 dark:bg-red-950 dark:text-red-400"
                >
                    {refreshError}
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
                        まだ投稿がありません
                    </h3>

                    <p className="mt-2 text-sm text-zinc-500">
                        好きな趣味について投稿してみましょう。
                    </p>
                </div>
            ) : (
                sortedPosts.map((post) => (
                    <PostCard
                        key={post.id}
                        post={post}
                        isLiked={post.is_liked}
                        onLike={toggleLike}
                        disabled={isActionDisabled}
                    />
                ))
            )}
        </div>
    );
}