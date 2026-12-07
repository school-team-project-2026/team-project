import { useState, useMemo, useSyncExternalStore} from 'react';
import type { Post } from '@/features/posts/types';
import { PostSearcher, type SortOption } from './PostSearcher';

const HISTORY_KEY = 'hobbysns_search_history_v1';
const MAX_HISTORY = 5;
const HISTORY_EVENT = 'search-history-change';

function subscribe(callback: () => void) {
  window.addEventListener('storage', callback);
  window.addEventListener(HISTORY_EVENT, callback);

  return () => {
    window.removeEventListener('storage', callback);
    window.removeEventListener(HISTORY_EVENT, callback);
  };
}

function getSnapshot(): string {
  try {
    return localStorage.getItem(HISTORY_KEY) ?? '[]';
  }catch {
    return '[]';
  }
}

function getServerSnapshot(): string {
  return '[]';
}

export function usePostSearch(initialPosts: Post[], initialQuery = '') {
  const trimmedInitialQuery = initialQuery.trim();
  const [query, setQuery] = useState(trimmedInitialQuery);
  const [submittedQuery, setSubmittedQuery] = useState(trimmedInitialQuery);
  // 初期状態はタブ未選択（null）
  const [selectedHobby, setSelectedHobby] = useState<string | null>(null);
  const [sortBy, setSortBy] = useState<SortOption>('newest');

  const rawHistory = useSyncExternalStore(
    subscribe,
    getSnapshot,
    getServerSnapshot
  );

  const history = useMemo<string[]>(() => {
    try { 
      const parsed = JSON.parse(rawHistory);

      if (
        Array.isArray(parsed) &&
        parsed.every((item) => typeof item === 'string')
      ) {
        return parsed.slice(0, MAX_HISTORY);
      }
      return [];
    } catch {
      return [];
    }
  }, [rawHistory]);

  const saveHistory = (next: string[]) => {
    try {
      window.localStorage.setItem(
        HISTORY_KEY,
        JSON.stringify(next.slice(0, MAX_HISTORY))
      );

      window.dispatchEvent(new Event(HISTORY_EVENT));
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
