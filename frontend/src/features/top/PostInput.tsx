"use client";

import PostForm from "@/features/posts/PostForm";
import { usePosts } from "@/features/posts/PostProvider";

export default function PostInput() {
    const { addPost } = usePosts();

    return <PostForm onPost={addPost} />;
}