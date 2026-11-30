'use client';

import { Sidebar } from '@/components/sidebar/sidebar';
import { Header } from '@/components/header/header';
import PostCard from '@/components/post/PostCard';
import { PostSearchBar } from '@/features/search/PostSearchBar';
import { PostFilterBar } from '@/features/search/PostFilterBar';
import { Post } from '@/features/search/Post';
import { usePostSearch } from '@/features/search/usePostSearch';

// 仮データ
const initialPosts = [
  new Post(1, 'これはサンプルの投稿です。', 'プログラミング', 10, '/images/posts/sample.jpg'),
  new Post(2, 'これは別のサンプルの投稿です。', '読書', 5),
  new Post(3, 'これはさらに別のサンプルの投稿です。', '旅行', 8),
];

const hobbies = ['すべて', 'プログラミング', '読書', '旅行'];

export default function Search_Home() {
  const {
    query,
    setQuery,
    selectedHobby,
    setSelectedHobby,
    sortBy,
    setSortBy,
    filteredPosts,
  } = usePostSearch(initialPosts);

  return (
    <div className="flex h-dvh flex-col">
      <Header />

      <div className="flex flex-1 min-h-0">
        <Sidebar />

        <main className="min-w-0 flex-1 overflow-y-auto bg-zinc-50 px-6 py-8 dark:bg-zinc-900">
          <div className="mx-auto max-w-3xl space-y-6">
            <div className="text-center">
              <h1 className="text-3xl font-semibold tracking-tight">
                探すホーム
              </h1>
            </div>

            <PostSearchBar query={query} onQueryChange={setQuery} />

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
