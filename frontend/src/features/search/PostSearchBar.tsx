"use client";

import {
    useState,
    useRef,
    useEffect,
    type FormEvent,
} from "react";

import { BiHistory, BiX } from "react-icons/bi";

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
        const handleClickOutside = (e: PointerEvent) => {
            if (
                containerRef.current &&
                !containerRef.current.contains(e.target as Node)
            ) {
                setIsOpen(false);
            }
        };

        document.addEventListener(
            "pointerdown",
            handleClickOutside
        );

        return () => {
            document.removeEventListener(
                "pointerdown",
                handleClickOutside
            );
        };
    }, []);

    const handleSubmit = (e: FormEvent) => {
        e.preventDefault();

        onSearch();
        setIsOpen(false);
    };

    return (
        <div
            ref={containerRef}
            className="relative w-full min-w-0"
            onKeyDown={(e) => {
                if (e.key === "Escape") {
                    setIsOpen(false);
                }
            }}
        >
            <form
                role="search"
                onSubmit={handleSubmit}
                className="flex w-full min-w-0 gap-2"
            >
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
                    className="min-h-11 min-w-0 flex-1 rounded-lg border border-zinc-300 bg-white px-3 py-2 text-base focus:border-indigo-500 focus:outline-none sm:px-4 dark:border-zinc-700 dark:bg-zinc-800"
                />

                <button
                    type="submit"
                    className="min-h-11 shrink-0 rounded-lg bg-zinc-900 px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-zinc-800 dark:bg-zinc-100 dark:text-zinc-900 dark:hover:bg-zinc-200"
                >
                    検索
                </button>
            </form>

            {isOpen && history.length > 0 && (
                <div className="absolute left-0 right-0 top-full z-30 mt-1.5 overflow-hidden rounded-xl border border-zinc-200 bg-white shadow-lg dark:border-zinc-700 dark:bg-zinc-800">
                    <div className="flex items-center justify-between gap-2 border-b border-zinc-100 px-3 py-1 sm:px-4 dark:border-zinc-700/70">
                        <span className="text-xs font-medium text-zinc-500">
                            最近の検索
                        </span>

                        <button
                            type="button"
                            onClick={() => {
                                onClearHistory();
                                setIsOpen(false);
                            }}
                            className="min-h-11 shrink-0 px-2 text-xs text-zinc-500 hover:text-red-500 hover:underline"
                        >
                            履歴を全削除
                        </button>
                    </div>

                    <ul className="max-h-[min(50dvh,20rem)] divide-y divide-zinc-50 overflow-y-auto py-1 dark:divide-zinc-700/40">
                        {history.map((item) => (
                            <li
                                key={item}
                                className="group flex min-w-0 items-center justify-between gap-2 px-3 transition-colors hover:bg-zinc-100 dark:hover:bg-zinc-700/60"
                            >
                                <button
                                    type="button"
                                    onClick={() => {
                                        onSearch(item);
                                        setIsOpen(false);
                                    }}
                                    className="flex min-h-11 min-w-0 flex-1 items-center gap-3 py-2 text-left text-sm text-zinc-700 dark:text-zinc-200"
                                >
                                    <BiHistory
                                        size={18}
                                        className="shrink-0 text-zinc-400"
                                    />

                                    <span className="min-w-0 truncate">
                                        {item}
                                    </span>
                                </button>

                                <button
                                    type="button"
                                    onClick={(e) => {
                                        e.stopPropagation();
                                        onRemoveHistory(item);
                                    }}
                                    aria-label={`${item}を履歴から削除`}
                                    className="flex min-h-11 min-w-11 shrink-0 items-center justify-center rounded-full text-zinc-500 transition-colors hover:bg-zinc-200 hover:text-zinc-700 dark:hover:bg-zinc-600 dark:hover:text-zinc-100"
                                >
                                    <BiX size={20} />
                                </button>
                            </li>
                        ))}
                    </ul>
                </div>
            )}
        </div>
    );
}