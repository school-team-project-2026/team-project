export type Post = {
    id: number;
    content: string;
    hobby: string;
    likes: number;
    createdAt?: Date | string;
    imageUrl?: string;
};