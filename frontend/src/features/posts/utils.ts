import type { Post, SortOption } from "./types";

export function getLikeCount(
    post: Post,
    likedPostIds: string[]
): number {
    return post.likes + (likedPostIds.includes(post.id) ? 1 : 0);
}

export function getHobbies(posts: Post[]): string[] {
    return [...new Set(
        posts.map((post) => post.hobby_label).filter(Boolean)
    )];
}

export function sortPosts(
    posts: Post[],
    sortBy: SortOption
): Post[] {
    return [...posts].sort((a, b) => {
        if (sortBy === "likes") {
            return b.likes - a.likes;
        }

        const timeA = new Date(a.created_at).getTime();
        const timeB = new Date(b.created_at).getTime();

        return timeB - timeA;
    });
}

export function filterPostsByHobby(
    posts: Post[],
    hobby: string
): Post[] {
    return posts.filter((post) =>
        hobby === "すべて" || post.hobby_label === hobby
    );
}