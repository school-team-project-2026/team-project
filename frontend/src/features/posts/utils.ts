import type { Post, SortOption } from "./types";

export function getLikeCount(
    post: Post,
    likedPostIds: number[]
): number {
    return post.likes + (likedPostIds.includes(post.id) ? 1 : 0);
}

export function getHobbies(posts: Post[]): string[] {
    return [...new Set(
        posts.map((post) => post.hobby).filter(Boolean)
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

        const timeA = a.createdAt
            ? new Date(a.createdAt).getTime()
            : 0;
        
            const timeB = b.createdAt
                ? new Date(b.createdAt).getTime()
                :0;

            if (timeA !== timeB) {
                return timeB - timeA;
            }

        return b.id - a.id;
    });
}

export function filterPostsByHobby(
    posts: Post[],
    hobby: string
): Post[] {
    return posts.filter((post) =>
        hobby === "すべて" || post.hobby === hobby
    );
}