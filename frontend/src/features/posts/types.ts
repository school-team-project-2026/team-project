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
    feedPosts: Post[];
    feedHobby: string | null;
    feedHasMore: boolean;
    isFiltering: boolean;
    filterError: string;

    loadMoreFeedPosts: () =>Promise<void>;

    setFeedHobby: (
        hobbyLabel: string | null
    ) => Promise<void>;

    isRefreshing: boolean;
    refreshError: string;
    refreshPosts: (scope?: "global" | "feed") => Promise<void>;
    
    shareRecommendation: (
        data: PostRecommendationShareCreate
    ) => Promise<void>;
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
    shared_recommendation: SharedRecommendation | null;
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

export type PostFeedRequest = {
    limit?: number;
    cursor?: string | null;
    hobby_label?: string;
};

export type PostFeedResponse = {
    items: PostResponse[];
    next_cursor: string | null;
};

export type FilteredFeed = {
    hobbyLabel: string;
    posts: Post[];
    nextCursor: string | null;
};

// 推薦結果の共有リクエスト
export type PostRecommendationShareCreate = {
    history_id: string;
    candidate_id: number;
    content: string;
};

// 投稿に含まれる推薦情報
export type SharedRecommendation = {
    candidate_id: number;
    name: string;
    domain: string;
};