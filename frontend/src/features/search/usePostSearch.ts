import { useState, useMemo } from 'react';
import type { Post } from '@/features/posts/types';
import { PostSearcher, SortOption } from './PostSearcher';

export function usePostSearch(initialPosts: Post[], initialQuery: string="") {
  const [query, setQuery] = useState(initialQuery);
  const [submittedQuery, setSubmittedQuery] = useState(initialQuery);
  const [selectedHobby, setSelectedHobby] = useState('すべて');
  const [sortBy, setSortBy] = useState<SortOption>('newest');

  const searcher = useMemo(() => new PostSearcher(initialPosts), [initialPosts]);

  const filteredPosts = useMemo(
    () => searcher.search(submittedQuery, selectedHobby, sortBy),
    [searcher, submittedQuery, selectedHobby, sortBy]
  );

  const executeSearch = () => {
    setSubmittedQuery(query);
  };

  return {
    query,
    setQuery,
    executeSearch,
    selectedHobby,
    setSelectedHobby,
    sortBy,
    setSortBy,
    filteredPosts,
  };
}
