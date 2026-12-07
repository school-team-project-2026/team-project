export type Post = {
    id: number;
    content: string;
    hobby: string;
    likes: number;
    createdAt?: Date | string;
    imageUrl?: string;
};

export type PostContextType = {
    posts: Post[];
    likedPostIds: number[];
    addPost: (hobby: string, content: string) => void;
    toggleLike: (id: number) => void;
};

export type SortOption = "newest" | "likes";