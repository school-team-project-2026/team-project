import { useState, useMemo } from 'react';
import { Post } from '@/components/post/PostCard';
import { PostSearcher, SortOption } from './PostSearcher';

export function usePostSearch(initialPosts: Post[]) {
  const [query, setQuery] = useState('');
  const [submittedQuery, setSubmittedQuery] = useState('');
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
