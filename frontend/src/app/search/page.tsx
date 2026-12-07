'use client';

import { Sidebar } from '@/components/sidebar/sidebar';
import { Header } from '@/components/header/header';
import PostCard from '@/components/post/PostCard';
import { PostSearchBar } from '@/features/search/PostSearchBar';
import { PostFilterBar } from '@/features/search/PostFilterBar';
import { usePostSearch } from '@/features/search/usePostSearch';
import { useSearchParams } from "next/navigation";
import {Suspense } from "react"; 
import type { Post } from '@/features/posts/types';

// 仮データ（PostCardと同じPost型を使用）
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

const hobbies = ['すべて', 'プログラミング', '読書', '旅行'];

function SearchContent() {
  const searchParams = useSearchParams();
  const initialQuery = searchParams.get("query") ?? "";

  return (
    <SearchScreen
      key={initialQuery}
      initialQuery={initialQuery}
    />    
  );
}

function SearchScreen({ initialQuery }: { initialQuery: string}) {
  const {
    query,
    setQuery,
    executeSearch,
    selectedHobby,
    setSelectedHobby,
    sortBy,
    setSortBy,
    filteredPosts,
  } = usePostSearch(initialPosts, initialQuery);

  return (
    <div className="flex h-dvh flex-col">
      <Header />

      <div className="flex flex-1 min-h-0">
        <Sidebar />

        <main className="min-w-0 flex-1 overflow-y-auto bg-zinc-50 px-6 py-8 dark:bg-zinc-900">
          <div className="mx-auto max-w-3xl space-y-6">
            <PostSearchBar
              query={query}
              onQueryChange={setQuery}
              onSearch={executeSearch}
            />

            <PostFilterBar
              hobbies={hobbies}
              selectedHobby={selectedHobby}
              onSelectHobby={setSelectedHobby}
              sortBy={sortBy}
              onSortChange={setSortBy}
            />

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
                <p className="py-12 text-center text-sm text-zinc-500">
                  一致する投稿が見つかりませんでした。
                </p>
              )}
            </div>
          </div>
        </main>
      </div>
    </div>
  );
}

export default function Search_Home(){
  return (
    <Suspense fallback={<p>読み込み中...</p>}>
      <SearchContent />
    </Suspense>
  );
}
