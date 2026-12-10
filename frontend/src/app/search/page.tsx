'use client';

import { useMemo, Suspense } from 'react';
import { useSearchParams } from 'next/navigation';
import { Sidebar } from '@/components/sidebar/sidebar';
import { Header } from '@/components/header/header';
import PostCard from '@/components/post/PostCard';
import { PostSearchBar } from '@/features/search/PostSearchBar';
import { PostFilterBar } from '@/features/search/PostFilterBar';
import { usePostSearch } from '@/features/search/usePostSearch';
import { usePosts } from '@/features/posts/PostProvider';
import { getLikeCount, getHobbies } from "@/features/posts/utils";
import AuthGuard from '@/features/auth/AuthGuard';

function SearchContent() {
  const searchParams = useSearchParams();
  const initialQuery = searchParams.get('query') ?? '';

  return <SearchScreen key={initialQuery} initialQuery={initialQuery} />;
}

function SearchScreen({ initialQuery }: { initialQuery: string }) {
  // 投稿データから重複を排除して趣味カテゴリを動的生成
  const { posts, likedPostIds, toggleLike } = usePosts();

  const hobbies = useMemo(() => {
    return ['すべて', ...getHobbies(posts)];
  }, [posts]);

  const searchablePosts = useMemo(() => {
    return posts.map((post) => ({
      ...post,
      likes: getLikeCount(post, likedPostIds),
    }));
  }, [posts, likedPostIds]);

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
  } = usePostSearch(searchablePosts, initialQuery);

  return (
    <AuthGuard>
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
                      <PostCard
                        key={post.id}
                        post={post}
                        isLiked={likedPostIds.includes(post.id)}
                        onLike={toggleLike}
                      />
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
    </AuthGuard>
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
