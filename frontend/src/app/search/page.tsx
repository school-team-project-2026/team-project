"use client";

import { useMemo, Suspense } from "react";
import { useSearchParams } from "next/navigation";

import { Sidebar } from "@/components/sidebar/sidebar";
import { Header } from "@/components/header/header";
import PostCard from "@/components/post/PostCard";

import { PostSearchBar } from "@/features/search/PostSearchBar";
import { PostFilterBar } from "@/features/search/PostFilterBar";
import { usePostSearch } from "@/features/search/usePostSearch";

import { usePosts } from "@/features/posts/PostProvider";
import { usePostActions } from "@/features/posts/usePostActions";
import PostEditForm from "@/features/posts/PostEditForm";

import { getHobbies } from "@/features/posts/utils";

import LikeFeedback from "@/features/posts/LikeFeedback";
import AuthGuard from "@/features/auth/AuthGuard";

function SearchContent() {
    const searchParams = useSearchParams();
    const initialQuery = searchParams.get("query") ?? "";

    return (
        <SearchScreen
            key={initialQuery}
            initialQuery={initialQuery}
        />
    );
}

function SearchScreen({
    initialQuery,
}: {
    initialQuery: string;
}) {
    const {
        posts,
        isLoading,
        isUpdating,
        isLoadingMore,
        hasMore,
        error,
        toggleLike,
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
        handleRefresh,
    } = usePostActions();

    // 趣味カテゴリの生成
    const hobbies = useMemo(() => {
        return ["すべて", ...getHobbies(posts)];
    }, [posts]);

    // 検索機能
    const {
        query,
        setQuery,
        executeSearch,
        selectedHobby,
        setSelectedHobby,
        sortBy,
        setSortBy,
        filteredPosts,
        hasSearched,
        history,
        removeHistoryItem,
        clearHistory,
        resetFilters,
        hasActiveFilters,
    } = usePostSearch(posts, initialQuery);

    return (
        <AuthGuard>
            <div className="flex h-dvh flex-col">
                <Header />

                <div className="flex min-h-0 flex-1">
                    <Sidebar />

                    <main className="min-w-0 flex-1 overflow-y-auto bg-zinc-50 px-6 py-8 dark:bg-zinc-900">
                        <div className="mx-auto max-w-3xl space-y-6">

                            {/* 検索バー */}
                            <PostSearchBar
                                query={query}
                                onQueryChange={setQuery}
                                onSearch={executeSearch}
                                history={history}
                                onRemoveHistory={removeHistoryItem}
                                onClearHistory={clearHistory}
                            />

                            {/* 検索条件 */}
                            <PostFilterBar
                                hobbies={hobbies}
                                selectedHobby={selectedHobby}
                                onSelectHobby={setSelectedHobby}
                                sortBy={sortBy}
                                onSortChange={setSortBy}
                            />

                            {/* 最新投稿の再取得 */}
                            <div className="flex justify-end">
                                <button
                                    type="button"
                                    onClick={handleRefresh}
                                    disabled={isRefreshDisabled}
                                    className="rounded-lg border border-zinc-300 px-4 py-2 text-sm font-medium transition-colors hover:bg-zinc-100 dark:border-zinc-600 dark:hover:bg-zinc-700 disabled:cursor-not-allowed disabled:opacity-50"
                                >
                                    {isRefreshing
                                        ? "取得中..."
                                        : "最新の投稿を取得"}
                                </button>
                            </div>

                            {/* 再取得エラー */}
                            {refreshError && (
                                <div
                                    role="alert"
                                    className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-600 dark:border-red-900 dark:bg-red-950 dark:text-red-400"
                                >
                                    {refreshError}
                                </div>
                            )}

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

                            <LikeFeedback />

                            {/* 削除エラー */}
                            {deleteError && (
                                <div
                                    role="alert"
                                    className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-600 dark:border-red-900 dark:bg-red-950 dark:text-red-400"
                                >
                                    {deleteError}
                                </div>
                            )}

                            {/* 投稿一覧の状態表示 */}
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
                            ) : !hasSearched ? (
                                <div className="py-24 text-center">
                                    <p className="text-2xl font-bold tracking-wide text-zinc-600 dark:text-zinc-300">
                                        新たな趣味を見つけよう
                                    </p>
                                </div>
                            ) : (
                                <>
                                    {/* 検索結果件数 */}
                                    <div className="flex items-center justify-between border-b border-zinc-200 pb-2 dark:border-zinc-800">
                                        <h2 className="text-lg font-semibold">
                                            検索結果
                                        </h2>

                                        <span className="text-sm text-zinc-500">
                                            {filteredPosts.length}件
                                        </span>
                                    </div>

                                    {/* 検索対象についての説明 */}
                                    {hasMore && (
                                        <p className="text-xs text-zinc-500">
                                            現在取得済みの投稿を検索しています。
                                            さらに投稿を取得することで検索対象を増やせます。
                                        </p>
                                    )}

                                    {/* 検索結果一覧 */}
                                    <div className="space-y-4">
                                        {filteredPosts.length > 0 ? (
                                            filteredPosts.map((post) => (
                                                <PostCard
                                                    key={post.id}
                                                    post={post}
                                                    isLiked={post.is_liked}
                                                    onLike={toggleLike}
                                                    onDelete={handleDelete}
                                                    onEdit={handleEdit}
                                                    disabled={isActionDisabled}
                                                />
                                            ))
                                        ) : (
                                            <div className="space-y-3 py-12 text-center">
                                                <p className="text-sm text-zinc-500">
                                                    {hasMore
                                                        ? "取得済みの投稿には一致するものがありません。"
                                                        : "一致する投稿が見つかりませんでした。"}
                                                </p>

                                                {hasActiveFilters && (
                                                    <button
                                                        type="button"
                                                        onClick={resetFilters}
                                                        className="rounded-lg border border-zinc-300 bg-white px-4 py-1.5 text-xs font-medium text-zinc-700 hover:bg-zinc-50 dark:border-zinc-700 dark:bg-zinc-800 dark:text-zinc-300"
                                                    >
                                                        検索条件をリセットする
                                                    </button>
                                                )}
                                            </div>
                                        )}
                                    </div>

                                    {/* ページネーション */}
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
                                                これ以上取得できる投稿はありません
                                            </p>
                                        ) : null}

                                        {/* 取得済み投稿数 */}
                                        <p className="text-xs text-zinc-500">
                                            {posts.length}件の投稿を取得済み
                                            （{filteredPosts.length}件一致）
                                        </p>
                                    </div>
                                </>
                            )}
                        </div>
                    </main>
                </div>
            </div>
        </AuthGuard>
    );
}

export default function Search_Home() {
    return (
        <Suspense
            fallback={
                <p className="p-6 text-sm text-zinc-500">
                    読み込み中...
                </p>
            }
        >
            <SearchContent />
        </Suspense>
    );
}