"use client";

import PostCard from "@/components/post/PostCard";
import { usePosts } from "@/features/posts/PostProvider";
import { usePostActions } from "@/features/posts/usePostActions";
import { sortPosts } from "@/features/posts/utils";
import LikeFeedback from "@/features/posts/LikeFeedback";

export default function HomeTimeline() {
    const {
        posts,
        toggleLike,
    } = usePosts();

    const { isActionDisabled } = usePostActions();

    const sortedPosts = sortPosts(posts, "newest");

    return (
        <div className="space-y-4">
            <LikeFeedback />

            {sortedPosts.map((post) => (
                <PostCard
                    key={post.id}
                    post={post}
                    isLiked={post.is_liked}
                    onLike={toggleLike}
                    disabled={isActionDisabled}
                />
            ))}
        </div>
    );
}