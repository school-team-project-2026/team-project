import { Post, SortOption } from './Post';

export class PostSearcher {
  constructor(private readonly posts: Post[]) {}

  search(query: string, hobby: string, sortBy: SortOption): Post[] {
    return this.posts
      .filter((post) => post.matchesQuery(query) && post.matchesHobby(hobby))
      .sort((a, b) => {
        if (sortBy === 'likes') return b.likes - a.likes;
        return b.id - a.id;
      });
  }
}
