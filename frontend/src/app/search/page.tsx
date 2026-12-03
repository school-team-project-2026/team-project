'use client';

import { useMemo, Suspense } from 'react';
import { useSearchParams } from 'next/navigation';
import { Sidebar } from '@/components/sidebar/sidebar';
import { Header } from '@/components/header/header';
import PostCard, { type Post } from '@/components/post/PostCard';
import { PostSearchBar } from '@/features/search/PostSearchBar';
import { PostFilterBar } from '@/features/search/PostFilterBar';
import { usePostSearch } from '@/features/search/usePostSearch';
import { mockPosts } from '@/features/sns/mockPosts';

// 既存の仮データ
const initialPosts: Post[] = [
  {
    id: 1,
    content: 'これはサンプルの投稿です。',
    hobby: 'プログラミング',
    likes: 10,
    createdAt: '2026-11-28T10:00:00Z',
    imageUrl: '/images/posts/sample.jpg',
  },
  {
    id: 2,
    content: 'これは別のサンプルの投稿です。',
    hobby: '読書',
    likes: 5,
    createdAt: '2026-11-29T15:30:00Z',
  },
  {
    id: 3,
    content: 'これはさらに別のサンプルの投稿です。',
    hobby: '旅行',
    likes: 8,
    createdAt: '2026-11-30T09:00:00Z',
  },
];

// ID重複を防ぎつつ既存の仮データと mockPosts を結合
const allPosts: Post[] = [
  ...initialPosts,
  ...mockPosts.map((post, index) => ({
    ...post,
    id: Number(post.id) + 100 + index,
  })),
];

function SearchContent() {
  const searchParams = useSearchParams();
  const initialQuery = searchParams.get('query') ?? '';

  return <SearchScreen key={initialQuery} initialQuery={initialQuery} />;
}

function SearchScreen({ initialQuery }: { initialQuery: string }) {
  // 投稿データから重複を排除して趣味カテゴリを動的生成
  const hobbies = useMemo(() => {
    const uniqueHobbies = Array.from(
      new Set(allPosts.map((post) => post.hobby).filter(Boolean))
    );
    return ['すべて', ...uniqueHobbies];
  }, []);

  const {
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
  } = usePostSearch(allPosts, initialQuery);

  return (
    <div className="flex h-dvh flex-col">
      <Header />
      <div className="flex min-h-0 flex-1">
        <Sidebar />
        <main className="min-w-0 flex-1 overflow-y-auto bg-zinc-50 px-6 py-8 dark:bg-zinc-900">
          <div className="mx-auto max-w-3xl space-y-6">
            <PostSearchBar
              query={query}
              onQueryChange={setQuery}
              onSearch={executeSearch}
              history={history}
              onRemoveHistory={removeHistoryItem}
              onClearHistory={clearHistory}
            />
            <PostFilterBar
              hobbies={hobbies}
              selectedHobby={selectedHobby}
              onSelectHobby={setSelectedHobby}
              sortBy={sortBy}
              onSortChange={setSortBy}
              hasActiveFilters={hasActiveFilters}
              onReset={resetFilters}
            />

            {!hasSearched ? (
              <div className="py-24 text-center">
                <p className="text-2xl font-bold tracking-wide text-zinc-600 dark:text-zinc-300">
                  新たな趣味を見つけよう
                </p>
              </div>
            ) : (
              <>
                <div className="flex items-center justify-between border-b border-zinc-200 pb-2 dark:border-zinc-800">
                  <h2 className="text-lg font-semibold">検索結果</h2>
                  <span className="text-sm text-zinc-500">
                    {filteredPosts.length}件
                  </span>
                </div>
                <div className="space-y-4">
                  {filteredPosts.length > 0 ? (
                    filteredPosts.map((post) => (
                      <PostCard key={post.id} post={post} />
                    ))
                  ) : (
                    <div className="space-y-3 py-12 text-center">
                      <p className="text-sm text-zinc-500">
                        一致する投稿が見つかりませんでした。
                      </p>
                      {hasActiveFilters && (
                        <button
                          type="button"
                          onClick={resetFilters}
                          className="rounded-lg border border-zinc-300 bg-white px-4 py-1.5 text-xs font-medium text-zinc-700 hover:bg-zinc-50 dark:border-zinc-700 dark:bg-zinc-800 dark:text-zinc-300"
                        >
                          検索条件をリセットする
                        </button>
                      )}
                    </div>
                  )}
                </div>
              </>
            )}
          </div>
        </main>
      </div>
    </div>
  );
}

export default function Search_Home() {
  return (
    <Suspense
      fallback={<p className="p-6 text-sm text-zinc-500">読み込み中...</p>}
    >
      <SearchContent />
    </Suspense>
  );
}
