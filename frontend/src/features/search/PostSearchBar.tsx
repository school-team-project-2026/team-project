'use client';

import { useState, useRef, useEffect, type FormEvent } from 'react';
import { BiHistory, BiX } from 'react-icons/bi';

interface PostSearchBarProps {
  query: string;
  onQueryChange: (value: string) => void;
  onSearch: (targetQuery?: string) => void;
  history: string[];
  onRemoveHistory: (item: string) => void;
  onClearHistory: () => void;
}

export function PostSearchBar({
  query,
  onQueryChange,
  onSearch,
  history,
  onRemoveHistory,
  onClearHistory,
}: PostSearchBarProps) {
  const [isOpen, setIsOpen] = useState(false);
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const handleClickOutside = (e: MouseEvent) => {
      if (
        containerRef.current &&
        !containerRef.current.contains(e.target as Node)
      ) {
        setIsOpen(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    onSearch();
    setIsOpen(false);
  };

  return (
    <div ref={containerRef} className="relative w-full">
      <form role="search" onSubmit={handleSubmit} className="flex w-full gap-2">
        <input
          type="search"
          aria-label="投稿を検索"
          value={query}
          onFocus={() => setIsOpen(true)}
          onClick={() => setIsOpen(true)}
          onChange={(e) => {
            onQueryChange(e.target.value);
            setIsOpen(true);
          }}
          placeholder="キーワードを入力..."
          className="flex-1 rounded-lg border border-zinc-300 bg-white px-4 py-2 text-sm focus:border-indigo-500 focus:outline-none dark:border-zinc-700 dark:bg-zinc-800"
        />
        <button
          type="submit"
          className="rounded-lg bg-zinc-900 px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-zinc-800 dark:bg-zinc-100 dark:text-zinc-900 dark:hover:bg-zinc-200"
        >
          検索
        </button>
      </form>

      {isOpen && history.length > 0 && (
        <div className="absolute left-0 right-0 top-full z-30 mt-1.5 overflow-hidden rounded-xl border border-zinc-200 bg-white shadow-lg dark:border-zinc-700 dark:bg-zinc-800">
          <div className="flex items-center justify-between border-b border-zinc-100 px-4 py-2 dark:border-zinc-700/70">
            <span className="text-xs font-medium text-zinc-400">
              最近の検索
            </span>
            <button
              type="button"
              onClick={() => {
                onClearHistory();
                setIsOpen(false);
              }}
              className="text-xs text-zinc-400 hover:text-red-500 hover:underline"
            >
              履歴を全削除
            </button>
          </div>

          <ul className="divide-y divide-zinc-50 py-1 dark:divide-zinc-700/40">
            {history.map((item) => (
              <li
                key={item}
                className="group flex items-center justify-between px-3 py-1.5 transition-colors hover:bg-zinc-100 dark:hover:bg-zinc-700/60"
              >
                <button
                  type="button"
                  onClick={() => {
                    onSearch(item);
                    setIsOpen(false);
                  }}
                  className="flex flex-1 items-center gap-3 py-1 text-left text-sm text-zinc-700 dark:text-zinc-200"
                >
                  <BiHistory size={16} className="shrink-0 text-zinc-400" />
                  <span className="truncate">{item}</span>
                </button>

                <button
                  type="button"
                  onClick={(e) => {
                    e.stopPropagation();
                    onRemoveHistory(item);
                  }}
                  aria-label={`${item}を履歴から削除`}
                  className="rounded-full p-1 text-zinc-400 opacity-70 transition-opacity hover:bg-zinc-200 hover:text-zinc-700 group-hover:opacity-100 dark:hover:bg-zinc-600 dark:hover:text-zinc-100"
                >
                  <BiX size={16} />
                </button>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
