"use client";

import type { ReactNode } from "react";

import type {
    Post,
    PostContextType,
    PostUpdate,
    PostRecommendationShareCreate,
} from "./types";

import { useAuth } from "@/features/auth/AuthProvider";

import {
    createContext,
    useContext,
    useState,
    useEffect,
    useRef,
} from "react";

import {
    getPostFeed,
    createPost,
    deletePost,
    updatePost,
    setPostLike,
    createRecommendationShare,
} from "./api";

import {
    validatePost,
    validateHobbyLabel,
    validatePostContent,
} from "./validation";

const POST_PAGE_SIZE = 20;

type FilteredFeed = {
    hobbyLabel: string;
    posts: Post[];
    nextCursor: string | null;
};

const PostContext = createContext<PostContextType | null>(null);

// 投稿の重複を防ぎながら結合
function mergePosts(
    currentPosts: Post[],
    newPosts: Post[]
): Post[] {
    const postMap = new Map<string, Post>();

    for (const post of currentPosts) {
        postMap.set(post.id, post);
    }

    for (const post of newPosts) {
        postMap.set(post.id, {
            ...postMap.get(post.id),
            ...post,
        });
    }

    return Array.from(postMap.values());
}

// 取得済み投稿の情報を更新
function updateKnownPosts(
    currentPosts: Post[],
    updatedPosts: Post[]
): Post[] {
    const updatedMap = new Map(
        updatedPosts.map((post) => [
            post.id,
            post,
        ])
    );

    return currentPosts.map((post) => {
        const updatedPost = updatedMap.get(post.id);

        return updatedPost
            ? { ...post, ...updatedPost }
            : post;
    });
}

function PostProviderContent({
    children,
    isAuthenticated,
}: {
    children: ReactNode;
    isAuthenticated: boolean;
}) {
    const [posts, setPosts] = useState<Post[]>([]);

    const [filteredFeed, setFilteredFeed] =
        useState<FilteredFeed | null>(null);

    const [isFiltering, setIsFiltering] =
        useState(false);

    const [filterError, setFilterError] =
        useState("");

    const [isLiking, setIsLiking] =
        useState(false);

    const [likeError, setLikeError] =
        useState("");

    const [isLoading, setIsLoading] =
        useState(isAuthenticated);

    const [isCreating, setIsCreating] =
        useState(false);

    const [isDeleting, setIsDeleting] =
        useState(false);

    const [isUpdating, setIsUpdating] =
        useState(false);

    const [isLoadingMore, setIsLoadingMore] =
        useState(false);

    const [isRefreshing, setIsRefreshing] =
        useState(false);

    const [refreshError, setRefreshError] =
        useState("");

    const [nextCursor, setNextCursor] =
        useState<string | null>(null);

    const [error, setError] = useState("");

    // 全投稿の追加取得可否
    const hasMore = nextCursor !== null;

    // SNSフィードの表示対象
    const feedPosts =
        filteredFeed?.posts ?? posts;

    const feedHobby =
        filteredFeed?.hobbyLabel ?? null;

    const feedHasMore = filteredFeed
        ? filteredFeed.nextCursor !== null
        : hasMore;

    // 通信の重複防止
    const requestLock = useRef(false);

    // アンマウント後の状態更新防止
    const isMounted = useRef(false);

    useEffect(() => {
        isMounted.current = true;

        return () => {
            isMounted.current = false;
        };
    }, []);

    // 通信開始の判定
    const canStartRequest = () => {
        return (
            isMounted.current &&
            isAuthenticated &&
            !isLoading &&
            !requestLock.current
        );
    };

    // 投稿の検索
    const findPost = (
        id: string
    ): Post | undefined => {
        return (
            filteredFeed?.posts.find(
                (post) => post.id === id
            ) ??
            posts.find(
                (post) => post.id === id
            )
        );
    };

    // 初回投稿一覧取得
    useEffect(() => {
        if (!isAuthenticated) return;

        let cancelled = false;

        const loadPosts = async () => {
            try {
                const data = await getPostFeed({
                    limit: POST_PAGE_SIZE,
                });

                if (cancelled) return;

                setPosts(
                    mergePosts([], data.items)
                );

                setNextCursor(data.next_cursor);
                setError("");
            } catch (err) {
                if (cancelled) return;

                setError(
                    err instanceof Error
                        ? err.message
                        : "投稿の取得に失敗しました。"
                );
            } finally {
                if (!cancelled) {
                    setIsLoading(false);
                }
            }
        };

        void loadPosts();

        return () => {
            cancelled = true;
        };
    }, [isAuthenticated]);

    // 最新投稿の再取得
    const refreshPosts = async (
        scope: "global" | "feed" = "global"
    ): Promise<void> => {
        if (!canStartRequest()) return;

        const hobbyLabel =
            scope === "feed" ? feedHobby : null;

        requestLock.current = true;

        setIsRefreshing(true);
        setRefreshError("");

        try {
            const data = await getPostFeed({
                limit: POST_PAGE_SIZE,
                ...(hobbyLabel !== null
                    ? { hobby_label: hobbyLabel }
                    : {}),
            });

            if (!isMounted.current) return;

            const refreshedPosts = mergePosts(
                [],
                data.items
            );

            if (hobbyLabel !== null) {
                // 趣味別フィードの再取得
                setFilteredFeed({
                    hobbyLabel,
                    posts: refreshedPosts,
                    nextCursor: data.next_cursor,
                });

                setPosts((prev) =>
                    updateKnownPosts(
                        prev,
                        refreshedPosts
                    )
                );

                setFilterError("");
            } else {
                // 全投稿の再取得
                setPosts(refreshedPosts);
                setNextCursor(data.next_cursor);
                setError("");

                // 趣味別フィードとの同期
                setFilteredFeed((prev) => {
                    if (!prev) return prev;

                    return {
                        ...prev,
                        posts: updateKnownPosts(
                            prev.posts,
                            refreshedPosts
                        ).filter(
                            (post) =>
                                post.hobby_label ===
                                prev.hobbyLabel
                        ),
                    };
                });

                if (scope === "feed") {
                    setFilterError("");
                }
            }
        } catch (err) {
            if (!isMounted.current) return;

            setRefreshError(
                err instanceof Error
                    ? err.message
                    : "最新投稿の取得に失敗しました。"
            );
        } finally {
            requestLock.current = false;

            if (isMounted.current) {
                setIsRefreshing(false);
            }
        }
    };

    // 全投稿の追加取得
    const loadMorePosts = async (): Promise<void> => {
        if (
            !canStartRequest() ||
            nextCursor === null
        ) {
            return;
        }

        requestLock.current = true;

        setIsLoadingMore(true);

        try {
            const data = await getPostFeed({
                limit: POST_PAGE_SIZE,
                cursor: nextCursor,
            });

            if (!isMounted.current) return;

            setPosts((prev) =>
                mergePosts(prev, data.items)
            );

            setNextCursor(data.next_cursor);

            setFilteredFeed((prev) => {
                if (!prev) return prev;

                return {
                    ...prev,
                    posts: updateKnownPosts(
                        prev.posts,
                        data.items
                    ).filter(
                        (post) =>
                            post.hobby_label ===
                            prev.hobbyLabel
                    ),
                };
            });
        } finally {
            requestLock.current = false;

            if (isMounted.current) {
                setIsLoadingMore(false);
            }
        }
    };

    // 趣味別フィードの切り替え
    const setFeedHobby = async (
        hobbyLabel: string | null
    ): Promise<void> => {
        if (!canStartRequest()) return;

        const normalizedHobby =
            hobbyLabel?.trim() || null;

        setFilterError("");
        setRefreshError("");

        // 絞り込み解除
        if (normalizedHobby === null) {
            setFilteredFeed(null);
            return;
        }

        // 同じ趣味の場合は再取得しない
        if (normalizedHobby === feedHobby) {
            return;
        }

        const validationError =
            validateHobbyLabel(normalizedHobby);

        if (validationError) {
            setFilterError(validationError);
            return;
        }

        requestLock.current = true;

        setIsFiltering(true);

        try {
            const data = await getPostFeed({
                limit: POST_PAGE_SIZE,
                hobby_label: normalizedHobby,
            });

            if (!isMounted.current) return;

            setFilteredFeed({
                hobbyLabel: normalizedHobby,
                posts: mergePosts([], data.items),
                nextCursor: data.next_cursor,
            });

            setPosts((prev) =>
                updateKnownPosts(
                    prev,
                    data.items
                )
            );
        } catch (err) {
            if (!isMounted.current) return;

            setFilterError(
                err instanceof Error
                    ? err.message
                    : "趣味別投稿の取得に失敗しました。"
            );
        } finally {
            requestLock.current = false;

            if (isMounted.current) {
                setIsFiltering(false);
            }
        }
    };

    // SNSフィードの追加取得
    const loadMoreFeedPosts =
        async (): Promise<void> => {
            if (!filteredFeed) {
                await loadMorePosts();
                return;
            }

            if (
                !canStartRequest() ||
                filteredFeed.nextCursor === null
            ) {
                return;
            }

            requestLock.current = true;

            setIsLoadingMore(true);

            try {
                const data = await getPostFeed({
                    limit: POST_PAGE_SIZE,
                    cursor: filteredFeed.nextCursor,
                    hobby_label: filteredFeed.hobbyLabel,
                });

                if (!isMounted.current) return;

                setFilteredFeed((prev) => {
                    if (!prev) return prev;

                    return {
                        ...prev,
                        posts: mergePosts(
                            prev.posts,
                            data.items
                        ),
                        nextCursor: data.next_cursor,
                    };
                });

                setPosts((prev) =>
                    updateKnownPosts(
                        prev,
                        data.items
                    )
                );
            } finally {
                requestLock.current = false;

                if (isMounted.current) {
                    setIsLoadingMore(false);
                }
            }
        };

    // 投稿一覧への追加処理を共通化
    const prependPost = (newPost: Post) => {
        setPosts((prev) => [
            newPost,
            ...prev.filter(
                (post) => post.id !== newPost.id
            ),
        ]);

        setFilteredFeed((prev) => {
            if (
                !prev ||
                prev.hobbyLabel !==
                    newPost.hobby_label
            ) {
                return prev;
            }

            return {
                ...prev,
                posts: [
                    newPost,
                    ...prev.posts.filter(
                        (post) =>
                            post.id !== newPost.id
                    ),
                ],
            };
        });
    };

    // 通常の投稿作成
    const addPost = async (
        hobby: string,
        content: string
    ): Promise<void> => {
        if (!canStartRequest()) {
            throw new Error(
                "現在、投稿できません。"
            );
        }

        const trimmedHobby = hobby.trim();
        const trimmedContent = content.trim();

        const validationError = validatePost(
            trimmedHobby,
            trimmedContent
        );

        if (validationError) {
            throw new Error(validationError);
        }

        requestLock.current = true;

        setIsCreating(true);

        try {
            const newPost = await createPost({
                hobby_label: trimmedHobby,
                content: trimmedContent,
            });

            if (!isMounted.current) return;

            prependPost(newPost);
        } finally {
            requestLock.current = false;

            if (isMounted.current) {
                setIsCreating(false);
            }
        }
    };

    // 推薦結果のSNS共有
    const shareRecommendation = async (
        data: PostRecommendationShareCreate
    ): Promise<void> => {
        if (!canStartRequest()) {
            throw new Error(
                "現在、推薦結果を共有できません。"
            );
        }

        const trimmedContent =
            data.content.trim();

        const validationError =
            validatePostContent(trimmedContent);

        if (validationError) {
            throw new Error(validationError);
        }

        if (!data.history_id.trim()) {
            throw new Error(
                "推薦履歴が見つかりません。"
            );
        }

        if (
            !Number.isInteger(data.candidate_id) ||
            data.candidate_id < 1 ||
            data.candidate_id > 2147483647
        ) {
            throw new Error(
                "推薦候補が正しくありません。"
            );
        }

        requestLock.current = true;

        setIsCreating(true);

        try {
            const newPost =
                await createRecommendationShare({
                    history_id: data.history_id.trim(),
                    candidate_id: data.candidate_id,
                    content: trimmedContent,
                });

            if (!isMounted.current) return;

            prependPost(newPost);
        } finally {
            requestLock.current = false;

            if (isMounted.current) {
                setIsCreating(false);
            }
        }
    };

    // 投稿削除
    const removePost = async (
        id: string
    ): Promise<void> => {
        if (!canStartRequest()) {
            throw new Error(
                "現在、投稿を削除できません。"
            );
        }

        const targetPost = findPost(id);

        if (!targetPost) {
            throw new Error(
                "投稿が見つかりません。"
            );
        }

        if (!targetPost.is_mine) {
            throw new Error(
                "他のユーザーの投稿は削除できません。"
            );
        }

        requestLock.current = true;

        setIsDeleting(true);

        try {
            await deletePost(id);

            if (!isMounted.current) return;

            setPosts((prev) =>
                prev.filter(
                    (post) => post.id !== id
                )
            );

            setFilteredFeed((prev) => {
                if (!prev) return prev;

                return {
                    ...prev,
                    posts: prev.posts.filter(
                        (post) => post.id !== id
                    ),
                };
            });
        } finally {
            requestLock.current = false;

            if (isMounted.current) {
                setIsDeleting(false);
            }
        }
    };

    // 投稿編集
    const editPost = async (
        id: string,
        data: PostUpdate
    ): Promise<void> => {
        if (!canStartRequest()) {
            throw new Error(
                "現在、投稿を編集できません。"
            );
        }

        const targetPost = findPost(id);

        if (!targetPost) {
            throw new Error(
                "投稿が見つかりません。"
            );
        }

        if (!targetPost.is_mine) {
            throw new Error(
                "他のユーザーの投稿は編集できません。"
            );
        }

        const updateData: PostUpdate = {};

        // 趣味ラベルの検証
        if (data.hobby_label !== undefined) {
            const hobbyLabel =
                data.hobby_label.trim();

            const validationError =
                validateHobbyLabel(hobbyLabel);

            if (validationError) {
                throw new Error(validationError);
            }

            if (
                hobbyLabel !==
                targetPost.hobby_label
            ) {
                updateData.hobby_label = hobbyLabel;
            }
        }

        // 投稿本文の検証
        if (data.content !== undefined) {
            const content = data.content.trim();

            const validationError =
                validatePostContent(content);

            if (validationError) {
                throw new Error(validationError);
            }

            if (content !== targetPost.content) {
                updateData.content = content;
            }
        }

        // 変更内容の確認
        if (
            Object.keys(updateData).length === 0
        ) {
            throw new Error(
                "変更された内容がありません。"
            );
        }

        requestLock.current = true;

        setIsUpdating(true);

        try {
            const updatedPost = await updatePost(
                id,
                updateData
            );

            if (!isMounted.current) return;

            setPosts((prev) =>
                updateKnownPosts(
                    prev,
                    [updatedPost]
                )
            );

            setFilteredFeed((prev) => {
                if (!prev) return prev;

                // 趣味が一致しなくなった場合
                if (
                    updatedPost.hobby_label !==
                    prev.hobbyLabel
                ) {
                    return {
                        ...prev,
                        posts: prev.posts.filter(
                            (post) => post.id !== id
                        ),
                    };
                }

                // 趣味が一致する場合
                return {
                    ...prev,
                    posts: mergePosts(
                        prev.posts,
                        [updatedPost]
                    ),
                };
            });
        } finally {
            requestLock.current = false;

            if (isMounted.current) {
                setIsUpdating(false);
            }
        }
    };

    // いいねの切り替え
    const toggleLike = async (
        id: string
    ): Promise<void> => {
        if (!canStartRequest()) return;

        const targetPost = findPost(id);

        if (!targetPost) return;

        requestLock.current = true;

        setIsLiking(true);
        setLikeError("");

        try {
            const result = await setPostLike(
                id,
                !targetPost.is_liked
            );

            if (!isMounted.current) return;

            const updatedPost: Post = {
                ...targetPost,
                like_count: result.like_count,
                is_liked: result.is_liked,
            };

            setPosts((prev) =>
                updateKnownPosts(
                    prev,
                    [updatedPost]
                )
            );

            setFilteredFeed((prev) => {
                if (!prev) return prev;

                return {
                    ...prev,
                    posts: updateKnownPosts(
                        prev.posts,
                        [updatedPost]
                    ),
                };
            });
        } catch (err) {
            if (!isMounted.current) return;

            setLikeError(
                err instanceof Error
                    ? err.message
                    : "いいねの処理に失敗しました。"
            );
        } finally {
            requestLock.current = false;

            if (isMounted.current) {
                setIsLiking(false);
            }
        }
    };

    return (
        <PostContext.Provider
            value={{
                posts,
                feedPosts,
                feedHobby,
                feedHasMore,
                isFiltering,
                filterError,
                isLiking,
                likeError,
                isLoading,
                isCreating,
                isDeleting,
                isUpdating,
                isLoadingMore,
                isRefreshing,
                refreshError,
                hasMore,
                error,
                addPost,
                shareRecommendation,
                removePost,
                editPost,
                loadMorePosts,
                loadMoreFeedPosts,
                setFeedHobby,
                refreshPosts,
                toggleLike,
            }}
        >
            {children}
        </PostContext.Provider>
    );
}

// 認証状態に応じた投稿状態のリセット
export function PostProvider({
    children,
}: {
    children: ReactNode;
}) {
    const { user, isLoading } = useAuth();

    const sessionKey = isLoading
        ? "loading"
        : user?.id ?? "guest";

    return (
        <PostProviderContent
            key={sessionKey}
            isAuthenticated={
                !isLoading && user !== null
            }
        >
            {children}
        </PostProviderContent>
    );
}

// 投稿Contextの取得
export function usePosts() {
    const context = useContext(PostContext);

    if (!context) {
        throw new Error(
            "usePosts must be used within a PostProvider"
        );
    }

    return context;
}