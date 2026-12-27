import PostCard from "@/components/post/PostCard";
import type { Post } from "@/features/posts/types";

type SnsTimelineProps = {
    posts: Post[];
    onLike: (id: string) => Promise<void>;
    onDelete: (id: string) => void;
    onEdit: (id: string) => void;
    disabled?: boolean;
};

export default function SnsTimeline({
    posts,
    onLike,
    onDelete,
    onEdit,
    disabled = false,
}: SnsTimelineProps) {
    return (
        <section className="space-y-4">
            <h2 className="text-xl font-semibold">
                新着投稿
            </h2>

            {posts.map((post) => (
                <PostCard
                    key={post.id}
                    post={post}
                    isLiked={post.is_liked}
                    onLike={onLike}
                    onDelete={onDelete}
                    onEdit={onEdit}
                    disabled={disabled}
                />
            ))}
        </section>
    );
}