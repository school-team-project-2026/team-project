export type SortOption = 'newest' | 'likes';

export class Post {
  constructor(
    public readonly id: number,
    public readonly content: string,
    public readonly hobby: string,
    public readonly likes: number,
    public readonly imageUrl?: string
  ) {}

  matchesQuery(query: string): boolean {
    if (!query) return true;
    const lowerQuery = query.toLowerCase();
    return (
      this.content.toLowerCase().includes(lowerQuery) ||
      this.hobby.toLowerCase().includes(lowerQuery)
    );
  }

  matchesHobby(hobby: string): boolean {
    return hobby === 'すべて' || this.hobby === hobby;
  }
}
