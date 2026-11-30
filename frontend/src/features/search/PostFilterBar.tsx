import { SortOption } from './PostSearcher';

interface PostFilterBarProps {
  hobbies: string[];
  selectedHobby: string;
  onSelectHobby: (hobby: string) => void;
  sortBy: SortOption;
  onSortChange: (sort: SortOption) => void;
}

export function PostFilterBar({
  hobbies,
  selectedHobby,
  onSelectHobby,
  sortBy,
  onSortChange,
}: PostFilterBarProps) {
  return (
    <div className="flex flex-wrap items-center justify-between gap-4">
      <div className="flex flex-wrap gap-2">
        {hobbies.map((hobby) => (
          <button
            key={hobby}
            type="button"
            onClick={() => onSelectHobby(hobby)}
            className={`rounded-full px-4 py-1.5 text-sm ${
              selectedHobby === hobby
                ? 'bg-zinc-900 font-medium text-white dark:bg-zinc-100 dark:text-zinc-900'
                : 'border border-zinc-300 bg-white dark:border-zinc-700 dark:bg-zinc-800'
            }`}
          >
            {hobby}
          </button>
        ))}
      </div>

      <select
        value={sortBy}
        onChange={(e) => onSortChange(e.target.value as SortOption)}
        className="rounded-lg border border-zinc-300 bg-white px-3 py-1.5 text-sm dark:border-zinc-700 dark:bg-zinc-800"
      >
        <option value="newest">新着順</option>
        <option value="likes">いいね順</option>
      </select>
    </div>
  );
}
