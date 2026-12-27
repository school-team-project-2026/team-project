import type { SortOption } from "./PostSearcher";

interface PostFilterBarProps {
    hobbies: string[];
    selectedHobby: string | null;
    onSelectHobby: (hobby: string | null) => void;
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
        <div className="flex min-w-0 flex-col gap-3 sm:flex-row sm:flex-wrap sm:items-center sm:justify-between">
            <div className="flex min-w-0 flex-wrap gap-2">
                {hobbies.map((hobby) => {
                    const isSelected = selectedHobby === hobby;

                    return (
                        <button
                            key={hobby}
                            type="button"
                            aria-pressed={isSelected}
                            onClick={() =>
                                onSelectHobby(
                                    isSelected ? null : hobby
                                )
                            }
                            className={`min-h-11 max-w-full rounded-full px-4 py-2 text-sm transition-colors [overflow-wrap:anywhere] ${
                                isSelected
                                    ? "bg-zinc-900 font-medium text-white dark:bg-zinc-100 dark:text-zinc-900"
                                    : "border border-zinc-300 bg-white hover:bg-zinc-50 dark:border-zinc-700 dark:bg-zinc-800 dark:hover:bg-zinc-700"
                            }`}
                        >
                            {hobby}
                        </button>
                    );
                })}
            </div>

            <div className="flex w-full items-center sm:w-auto">
                <select
                    aria-label="並び替え"
                    value={sortBy}
                    onChange={(e) =>
                        onSortChange(e.target.value as SortOption)
                    }
                    className="min-h-11 w-full rounded-lg border border-zinc-300 bg-white px-3 py-2 text-base sm:w-auto dark:border-zinc-700 dark:bg-zinc-800"
                >
                    <option value="newest">新着順</option>
                    <option value="likes">いいね順</option>
                </select>
            </div>
        </div>
    );
}