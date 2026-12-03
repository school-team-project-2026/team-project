import { useState, useMemo, useEffect } from 'react';
import type { Post } from '@/components/post/PostCard';
import { PostSearcher, type SortOption } from './PostSearcher';

const HISTORY_KEY = 'hobbysns_search_history_v1';
const MAX_HISTORY = 5;

export function usePostSearch(initialPosts: Post[], initialQuery = '') {
  const trimmedInitialQuery = initialQuery.trim();
  const [query, setQuery] = useState(trimmedInitialQuery);
  const [submittedQuery, setSubmittedQuery] = useState(trimmedInitialQuery);
  // 初期状態はタブ未選択（null）
  const [selectedHobby, setSelectedHobby] = useState<string | null>(null);
  const [sortBy, setSortBy] = useState<SortOption>('newest');
  const [history, setHistory] = useState<string[]>([]);

  useEffect(() => {
    try {
      const saved = window.localStorage.getItem(HISTORY_KEY);
      if (saved) {
        setHistory(JSON.parse(saved));
      }
    } catch {
      // パースエラー時などは何もしない
    }
  }, []);

  const saveHistory = (next: string[]) => {
    setHistory(next);
    try {
      window.localStorage.setItem(HISTORY_KEY, JSON.stringify(next));
    } catch {
      // ストレージ容量制限などのエラー対策
    }
  };

  const searcher = useMemo(() => new PostSearcher(initialPosts), [initialPosts]);

  // キーワード検索を実行したか、またはタブを選択しているか
  const hasSearched = submittedQuery !== '' || selectedHobby !== null;

  const filteredPosts = useMemo(() => {
    if (!hasSearched) return [];
    // タブ未選択（null）でキーワード検索だけした場合は 'すべて' として検索
    return searcher.search(submittedQuery, selectedHobby ?? 'すべて', sortBy);
  }, [searcher, submittedQuery, selectedHobby, sortBy, hasSearched]);

  const executeSearch = (targetQuery?: string) => {
    const keyword = (targetQuery ?? query).trim();
    if (targetQuery !== undefined) {
      setQuery(keyword);
    }
    setSubmittedQuery(keyword);

    if (keyword) {
      const next = [keyword, ...history.filter((h) => h !== keyword)].slice(
        0,
        MAX_HISTORY
      );
      saveHistory(next);
    }
  };

  const removeHistoryItem = (target: string) => {
    saveHistory(history.filter((h) => h !== target));
  };

  const clearHistory = () => {
    saveHistory([]);
  };

  const resetFilters = () => {
    setQuery('');
    setSubmittedQuery('');
    setSelectedHobby(null);
    setSortBy('newest');
  };

  const hasActiveFilters = hasSearched || sortBy !== 'newest';

  return {
    query,
    setQuery,
    executeSearch,
    selectedHobby,
    setSelectedHobby,
    sortBy,
    setSortBy,
    filteredPosts,
    hasSearched,
    history,
    removeHistoryItem,
    clearHistory,
    resetFilters,
    hasActiveFilters,
  };
}
