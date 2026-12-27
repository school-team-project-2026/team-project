"use client";

import { useState } from "react";
import { usePosts } from "./PostProvider";
import type { PostUpdate } from "./types";

export function usePostActions(
    scope: "global" | "feed" = "global"
) {
    const [deleteError, setDeleteError] =
        useState("");

    const [loadMoreError, setLoadMoreError] =
        useState("");

    const [editingPostId, setEditingPostId] =
        useState<string | null>(null);

    const {
        posts: allPosts,
        feedPosts,
        isLoading,
        isCreating,
        isDeleting,
        isUpdating,
        isLoadingMore,
        isLiking,
        isFiltering,
        isRefreshing,
        refreshError,
        hasMore: allHasMore,
        feedHasMore,
        error,
        removePost,
        editPost,
        loadMorePosts: loadMoreAllPosts,
        loadMoreFeedPosts,
        refreshPosts,
    } = usePosts();

    // 使用する投稿一覧の切り替え
    const posts =
        scope === "feed" ? feedPosts : allPosts;

    const hasMore =
        scope === "feed" ? feedHasMore : allHasMore;

    const loadMorePosts =
        scope === "feed"
            ? loadMoreFeedPosts
            : loadMoreAllPosts;

    // 編集対象の投稿
    const editingPost = posts.find(
        (post) => post.id === editingPostId
    );

    // 通信状態の共通管理
    const isBusy =
        isLoading ||
        isCreating ||
        isDeleting ||
        isUpdating ||
        isLoadingMore ||
        isLiking ||
        isFiltering ||
        isRefreshing;

    // 投稿操作の制限
    const isActionDisabled =
        isBusy ||
        !!editingPost ||
        !!error;

    // 再取得操作の制限
    const isRefreshDisabled =
        isBusy || !!editingPost;

    // 投稿削除
    const handleDelete = async (
        id: string
    ): Promise<void> => {
        if (isActionDisabled) return;

        const targetPost = posts.find(
            (post) => post.id === id
        );

        if (!targetPost || !targetPost.is_mine) {
            return;
        }

        const confirmed = window.confirm(
            "この投稿を削除しますか？"
        );

        if (!confirmed) return;

        setDeleteError("");

        try {
            await removePost(id);
        } catch (err) {
            setDeleteError(
                err instanceof Error
                    ? err.message
                    : "投稿の削除に失敗しました。"
            );
        }
    };

    // 編集対象の選択
    const handleEdit = (id: string) => {
        if (isActionDisabled) return;

        const targetPost = posts.find(
            (post) => post.id === id
        );

        if (!targetPost || !targetPost.is_mine) {
            return;
        }

        setDeleteError("");
        setEditingPostId(id);
    };

    // 投稿編集の保存
    const handleSaveEdit = async (
        id: string,
        data: PostUpdate
    ): Promise<void> => {
        if (
            !editingPost ||
            editingPost.id !== id ||
            !editingPost.is_mine
        ) {
            throw new Error(
                "編集対象の投稿が見つかりません。"
            );
        }

        await editPost(id, data);

        setEditingPostId(null);
    };

    // 投稿編集のキャンセル
    const handleCancelEdit = () => {
        if (isUpdating) return;

        setEditingPostId(null);
    };

    // 投稿の追加取得
    const handleLoadMore = async (): Promise<void> => {
        if (isActionDisabled || !hasMore) {
            return;
        }

        setLoadMoreError("");

        try {
            await loadMorePosts();
        } catch (err) {
            setLoadMoreError(
                err instanceof Error
                    ? err.message
                    : "投稿の追加取得に失敗しました。"
            );
        }
    };

    // 追加取得エラーのリセット
    const clearLoadMoreError = () => {
        setLoadMoreError("");
    };

    // 最新投稿の再取得
    const handleRefresh = async (): Promise<void> => {
        if (isRefreshDisabled) return;

        setLoadMoreError("");
        setDeleteError("");

        await refreshPosts(scope);
    };

    return {
        editingPost,
        isBusy,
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
    };
}