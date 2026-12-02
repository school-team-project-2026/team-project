import PostCard from "@/components/post/PostCard";
import type { Post } from "@/components/post/PostCard";

type SnsTimelineProps = {
    posts: Post[];
    likedPostIds: number[];
    onLike: (id: number) => void;
};

export default function SnsTimeline({ posts, likedPostIds, onLike, }: SnsTimelineProps) {
    return (
        <section className="space-y-4">
            <h2 className="text-xl font-semibold">
                新着投稿
            </h2>

            {posts.map((post) => {
                const isLiked = likedPostIds.includes(post.id);
                return(
                    <PostCard
                        key={post.id}
                        post={{
                            ...post,
                            likes: post.likes + (isLiked ? 1 : 0),
                        }}

                        isLiked={isLiked}
                        onLike={onLike}
                    />
                );
            })}
        </section>
    );
}