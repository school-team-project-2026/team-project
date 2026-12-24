"use client";

import type { ReactNode } from "react";
import type {
    Post,
    PostContextType,
    PostUpdate,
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
    getPosts,
    createPost,
    deletePost,
    updatePost,
    setPostLike,
} from "./api";

import {
    validatePost,
    validateHobbyLabel,
    validatePostContent,
} from "./validation";

const POST_PAGE_SIZE = 20;

const PostContext = createContext<PostContextType | null>(null);

function PostProviderContent({
    children,
    isAuthenticated,
}: {
    children: ReactNode;
    isAuthenticated: boolean;
}) {
    const [posts, setPosts] = useState<Post[]>([]);

    const [isLiking, setIsLiking] = useState(false);
    const [likeError, setLikeError] = useState("");

    const [isLoading, setIsLoading] = useState(isAuthenticated);
    const [isCreating, setIsCreating] = useState(false);
    const [isDeleting, setIsDeleting] = useState(false);
    const [isUpdating, setIsUpdating] = useState(false);

    const [isLoadingMore, setIsLoadingMore] = useState(false);
    const [hasMore, setHasMore] = useState(false);
    const [offset, setOffset] = useState(0);

    const [error, setError] = useState("");

    // 通信の重複を防止するロック
    const requestLock = useRef(false);

    // アンマウント後の状態更新を防止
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

    // 初回の投稿一覧取得
    useEffect(() => {
        if (!isAuthenticated) return;

        let cancelled = false;

        const loadPosts = async () => {
            try {
                const data = await getPosts(
                    POST_PAGE_SIZE,
                    0
                );

                if (cancelled) return;

                setPosts(data);

                setOffset(data.length);

                setHasMore(
                    data.length === POST_PAGE_SIZE
                );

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

    // 投稿の追加取得
    const loadMorePosts = async (): Promise<void> => {
        if (!canStartRequest() || !hasMore) {
            return;
        }

        requestLock.current = true;
        setIsLoadingMore(true);

        try {
            const data = await getPosts(
                POST_PAGE_SIZE,
                offset
            );

            if (!isMounted.current) return;

            setPosts((prev) => {
                const existingIds = new Set(
                    prev.map((post) => post.id)
                );

                const newPosts: Post[] = data.filter((post) => {
                        if (existingIds.has(post.id)) {
                            return false;
                        }

                        existingIds.add(post.id);
                        return true;
                    });

                return [...prev, ...newPosts];
            });

            setOffset((prev) => prev + data.length);

            setHasMore(
                data.length === POST_PAGE_SIZE
            );
        } finally {
            requestLock.current = false;

            if (isMounted.current) {
                setIsLoadingMore(false);
            }
        }
    };

    // 投稿作成
    const addPost = async (
        hobby: string,
        content: string
    ): Promise<void> => {
        if (!canStartRequest()) {
            throw new Error("現在、投稿できません。");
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
            const data = await createPost({
                hobby_label: trimmedHobby,
                content: trimmedContent,
            });

            if (!isMounted.current) return;

            const newPost: Post = data;

            setPosts((prev) => [newPost, ...prev]);

            // 新規投稿による取得位置の調整
            setOffset((prev) => prev + 1);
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
            throw new Error("現在、投稿を削除できません。");
        }

        const targetPost = posts.find(
            (post) => post.id === id
        );

        if (!targetPost) {
            throw new Error("投稿が見つかりません。");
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
                prev.filter((post) => post.id !== id)
            );

            // 投稿削除による取得位置の調整
            setOffset((prev) =>
                Math.max(0, prev - 1)
            );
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
            throw new Error("現在、投稿を編集できません。");
        }

        const targetPost = posts.find(
            (post) => post.id === id
        );

        if (!targetPost) {
            throw new Error("投稿が見つかりません。");
        }

        if (!targetPost.is_mine) {
            throw new Error(
                "他のユーザーの投稿は編集できません。"
            );
        }

        const updateData: PostUpdate = {};

        // 趣味ラベルの検証
        if (data.hobby_label !== undefined) {
            const hobbyLabel = data.hobby_label.trim();

            const validationError =
                validateHobbyLabel(hobbyLabel);

            if (validationError) {
                throw new Error(validationError);
            }

            if (hobbyLabel !== targetPost.hobby_label) {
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
        if (Object.keys(updateData).length === 0) {
            throw new Error("変更された内容がありません。");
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
                prev.map((post) =>
                    post.id === id
                        ? {
                            ...post,
                            ...updatedPost,
                            likes: updatedPost.like_count,
                        }
                        : post
                )
            );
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

        const targetPost = posts.find(
            (post) => post.id === id
        );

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

            setPosts((prev) =>
                prev.map((post) =>
                    post.id === id
                        ? {
                            ...post,
                            like_count: result.like_count,
                            is_liked: result.is_liked,
                            likes: result.like_count,
                        }
                        : post
                )
            );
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
                isLiking,
                likeError,
                isLoading,
                isCreating,
                isDeleting,
                isUpdating,
                isLoadingMore,
                hasMore,
                error,
                addPost,
                removePost,
                editPost,
                loadMorePosts,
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
            isAuthenticated={!isLoading && user !== null}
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