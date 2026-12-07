"use client";

import { createContext, useContext, useState } from "react";
import type { ReactNode } from "react";
import type { Post, PostContextType } from "./types";
import { mockPosts } from "./mockPosts";

const PostContext = createContext<PostContextType | null>(null);

export function PostProvider({ children }: { children: ReactNode}) {
    const [posts, setPosts] = useState<Post[]>(mockPosts);
    const [likedPostIds, setLikedPostIds] = useState<number[]>([]);

    const addPost = (hobby: string, content: string) => {
        if(!hobby.trim() || !content.trim()) {
            return;
        }

        const newPost: Post = {
            id: Date.now(),
            hobby: hobby.trim(),
            content: content.trim(),
            likes: 0,
            createdAt: new Date().toISOString(),
        };

        setPosts((prev) => [newPost, ...prev]);
    };

    const toggleLike = (id: number) => {
        setLikedPostIds((prev) => 
            prev.includes(id)
                ? prev.filter((postId) => postId !== id)
                : [...prev, id]
        );
    };

    return (
        <PostContext.Provider
            value={{
                posts,
                likedPostIds,
                addPost,
                toggleLike,
            }}
        >
            {children}
        </PostContext.Provider>
    );

}

export function usePosts() {
    const context = useContext(PostContext);

    if (!context) {
        throw new Error("usePosts must be used within a PostProvider");
    }
    return context;
}