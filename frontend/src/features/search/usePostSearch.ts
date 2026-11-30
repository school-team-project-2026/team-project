import { useState, useMemo } from 'react';
import { Post, SortOption } from './Post';
import { PostSearcher } from './PostSearcher';

export function usePostSearch(initialPosts: Post[]) {
  const [query, setQuery] = useState('');
  const [selectedHobby, setSelectedHobby] = useState('すべて');
  const [sortBy, setSortBy] = useState<SortOption>('newest');

  const searcher = useMemo(() => new PostSearcher(initialPosts), [initialPosts]);
  const filteredPosts = useMemo(
    () => searcher.search(query, selectedHobby, sortBy),
    [searcher, query, selectedHobby, sortBy]
  );

  return {
    query,
    setQuery,
    selectedHobby,
    setSelectedHobby,
    sortBy,
    setSortBy,
    filteredPosts,
  };
}
