interface PostSearchBarProps {
  query: string;
  onQueryChange: (value: string) => void;
  onSearch: () => void; // ← これが抜けていました
}

export function PostSearchBar({
  query,
  onQueryChange,
  onSearch,
}: PostSearchBarProps) {
  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    onSearch(); // ← 検索ボタンを押したときに実行
  };

  return (
    <form onSubmit={handleSubmit} className="flex w-full gap-2">
      <input
        type="search"
        value={query}
        onChange={(e) => onQueryChange(e.target.value)}
        placeholder="キーワードを入力..."
        className="flex-1 rounded-lg border border-zinc-300 bg-white px-4 py-2 text-sm dark:border-zinc-700 dark:bg-zinc-800"
      />
      <button
        type="submit"
        className="rounded-lg bg-zinc-900 px-4 py-2 text-sm font-medium text-white dark:bg-zinc-100 dark:text-zinc-900"
      >
        検索
      </button>
    </form>
  );
}
