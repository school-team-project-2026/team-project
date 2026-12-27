import type { Post, SortOption } from "@/features/posts/types";

import {
    sortPosts,
    filterPostsByHobby,
} from "@/features/posts/utils";

export type { SortOption } from "@/features/posts/types";

export class PostSearcher {
    constructor(private readonly posts: Post[]) {}

    search(
        query: string,
        hobby: string,
        sortBy: SortOption
    ): Post[] {
        const trimmedQuery = query.trim().toLowerCase();

        const hobbyFilteredPosts = filterPostsByHobby(
            this.posts,
            hobby
        );

        const filteredPosts = hobbyFilteredPosts.filter((post) =>
            !trimmedQuery ||
            post.content.toLowerCase().includes(trimmedQuery) ||
            post.hobby_label.toLowerCase().includes(trimmedQuery) ||
            post.shared_recommendation?.name.toLowerCase().includes(trimmedQuery) ||
            post.shared_recommendation?.domain.toLowerCase().includes(trimmedQuery)
        );

        return sortPosts(filteredPosts, sortBy);
    }
}