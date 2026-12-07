import type { Post } from '@/components/post/PostCard';

export type SortOption = 'newest' | 'likes';

export class PostSearcher {
  constructor(private readonly posts: Post[]) {}

  search(query: string, hobby: string, sortBy: SortOption): Post[] {
    const trimmedQuery = query.trim().toLowerCase();

    return this.posts
      .filter((post) => {
        const matchesQuery =
          !trimmedQuery ||
          post.content.toLowerCase().includes(trimmedQuery) ||
          post.hobby.toLowerCase().includes(trimmedQuery);

        const matchesHobby = hobby === 'すべて' || post.hobby === hobby;

        return matchesQuery && matchesHobby;
      })
      .sort((a, b) => {
        if (sortBy === 'likes') return b.likes - a.likes;
        const timeA = a.createdAt ? new Date(a.createdAt).getTime() : 0;
        const timeB = b.createdAt ? new Date(b.createdAt).getTime() : 0;
        if (timeB !== timeA) return timeB - timeA;
        return Number(b.id) - Number(a.id);
      });
  }
}
