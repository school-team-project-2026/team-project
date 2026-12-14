export type Post = PostResponse & {
    likes: number;
    imageUrl?: string;
};

export type PostContextType = {
    posts: Post[];
    likedPostIds: string[];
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
    toggleLike: (id: string) => void;
};

export type SortOption = "newest" | "likes";

export type PostResponse = {
    id: string;
    hobby_label: string;
    content: string;
    created_at: string;
    updated_at: string;
    is_mine: boolean;
};

export type PostCreate = {
    hobby_label: string;
    content: string;
};

export type PostUpdate = {
    hobby_label?: string;
    content?: string;
}