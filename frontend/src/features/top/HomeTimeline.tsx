"use client";

import PostCard from "@/components/post/PostCard"; 
import { usePosts } from "@/features/posts/PostProvider";
import { getLikeCount, sortPosts } from "@/features/posts/utils";

export default function HomeTimeline() {
    const { posts, likedPostIds, toggleLike } = usePosts();

    const sortedPosts = sortPosts(posts, "newest");

    return (
        <div className="space-y-4">
            {sortedPosts.map((post) => {
                const isLiked = likedPostIds.includes(post.id);

                return (
                    <PostCard
                        key={post.id}
                        post={{
                            ...post,
                            likes: getLikeCount(post, likedPostIds),
                        }}
                        isLiked={isLiked}
                        onLike={toggleLike}
                    />
                );
            })}
        </div>
    )
}