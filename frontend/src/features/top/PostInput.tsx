"use client";

import PostForm from "@/features/posts/PostForm";

import { usePosts } from "@/features/posts/PostProvider";

import {
    usePostActions,
} from "@/features/posts/usePostActions";

export default function PostInput() {
    const {
        addPost,
        isCreating,
    } = usePosts();

    const {
        isActionDisabled,
    } = usePostActions();

    return (
        <PostForm
            onPost={addPost}
            isCreating={isCreating}
            disabled={isActionDisabled}
        />
    );
}