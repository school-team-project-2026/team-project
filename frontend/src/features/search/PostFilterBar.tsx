import { BiReset } from 'react-icons/bi';
import type { SortOption } from './PostSearcher';

interface PostFilterBarProps {
  hobbies: string[];
  selectedHobby: string | null;
  onSelectHobby: (hobby: string | null) => void;
  sortBy: SortOption;
  onSortChange: (sort: SortOption) => void;
  hasActiveFilters: boolean;
  onReset: () => void;
}

export function PostFilterBar({
  hobbies,
  selectedHobby,
  onSelectHobby,
  sortBy,
  onSortChange,
  hasActiveFilters,
  onReset,
}: PostFilterBarProps) {
  return (
    <div className="flex flex-wrap items-center justify-between gap-4">
      <div className="flex flex-wrap gap-2">
        {hobbies.map((hobby) => {
          const isSelected = selectedHobby === hobby;
          return (
            <button
              key={hobby}
              type="button"
              onClick={() => onSelectHobby(isSelected ? null : hobby)}
              className={`rounded-full px-4 py-1.5 text-sm transition-colors ${
                isSelected
                  ? 'bg-zinc-900 font-medium text-white dark:bg-zinc-100 dark:text-zinc-900'
                  : 'border border-zinc-300 bg-white hover:bg-zinc-50 dark:border-zinc-700 dark:bg-zinc-800 dark:hover:bg-zinc-700'
              }`}
            >
              {hobby}
            </button>
          );
        })}
      </div>

      <div className="flex items-center gap-2">
        {hasActiveFilters && (
          <button
            type="button"
            onClick={onReset}
            className="inline-flex items-center gap-1 rounded-lg border border-zinc-300 bg-white px-3 py-1.5 text-xs font-medium text-zinc-600 transition-colors hover:bg-zinc-100 dark:border-zinc-700 dark:bg-zinc-800 dark:text-zinc-300 dark:hover:bg-zinc-700"
          >
            <BiReset size={15} />
            リセット
          </button>
        )}

        <select
          aria-label="並び替え"
          value={sortBy}
          onChange={(e) => onSortChange(e.target.value as SortOption)}
          className="rounded-lg border border-zinc-300 bg-white px-3 py-1.5 text-sm dark:border-zinc-700 dark:bg-zinc-800"
        >
          <option value="newest">新着順</option>
          <option value="likes">いいね順</option>
        </select>
      </div>
    </div>
  );
}

