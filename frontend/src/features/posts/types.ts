export type Post = PostResponse & {
    imageUrl?: string;
};

export type PostContextType = {
    posts: Post[];
    isLiking: boolean;
    likeError: string;
    isLoading: boolean;
    isCreating: boolean;
    isDeleting: boolean;
    isUpdating: boolean;
    isLoadingMore: boolean;
    hasMore: boolean;
    error: string;
    addPost: (hobby: string, content: string) => Promise<void>;
    removePost: (id: string) => Promise<void>;
    editPost: (id: string, data: PostUpdate) => Promise<void>;
    loadMorePosts: () => Promise<void>;
    toggleLike: (id: string) => Promise<void>;
};

export type SortOption = "newest" | "likes";

export type PostResponse = {
    id: string;
    hobby_label: string;
    content: string;
    created_at: string;
    updated_at: string;
    is_mine: boolean;
    like_count: number;
    is_liked: boolean;
};

export type PostCreate = {
    hobby_label: string;
    content: string;
};

export type PostUpdate = {
    hobby_label?: string;
    content?: string;
}

export type PostLikeResponse = {
    post_id: string;
    like_count: number;
    is_liked: boolean;
};