"use client";

import {
    useState,
    useMemo,
    useCallback,
    useEffect,
    useSyncExternalStore,
} from "react";

import type { Post } from "@/features/posts/types";
import { useAuth } from "@/features/auth/AuthProvider";

import {
    PostSearcher,
    type SortOption,
} from "./PostSearcher";

const HISTORY_KEY_PREFIX = "hobbysns_search_history_v2";
const LEGACY_HISTORY_KEY = "hobbysns_search_history_v1";
const MAX_HISTORY = 5;
const HISTORY_EVENT = "search-history-change";

function subscribe(callback: () => void) {
    window.addEventListener("storage", callback);
    window.addEventListener(HISTORY_EVENT, callback);

    return () => {
        window.removeEventListener("storage", callback);
        window.removeEventListener(HISTORY_EVENT, callback);
    };
}

function getServerSnapshot(): string {
    return "[]";
}

export function usePostSearch(
    initialPosts: Post[],
    initialQuery = ""
) {
    const { user } = useAuth();

    const historyKey = user
        ? `${HISTORY_KEY_PREFIX}:${user.id}`
        : null;

    const trimmedInitialQuery = initialQuery.trim();

    const [query, setQuery] = useState(trimmedInitialQuery);

    const [submittedQuery, setSubmittedQuery] =
        useState(trimmedInitialQuery);

    const [selectedHobby, setSelectedHobby] =
        useState<string | null>(null);

    const [sortBy, setSortBy] =
        useState<SortOption>("newest");

    // 旧方式の共有検索履歴を削除
    useEffect(() => {
        try {
            window.localStorage.removeItem(
                LEGACY_HISTORY_KEY
            );
        } catch {
            // ストレージ利用不可の場合も処理を継続
        }
    }, []);

    // ログイン中のユーザーの検索履歴を取得
    const getSnapshot = useCallback((): string => {
        if (!historyKey) return "[]";

        try {
            return window.localStorage.getItem(
                historyKey
            ) ?? "[]";
        } catch {
            return "[]";
        }
    }, [historyKey]);

    const rawHistory = useSyncExternalStore(
        subscribe,
        getSnapshot,
        getServerSnapshot
    );

    const history = useMemo<string[]>(() => {
        try {
            const parsed = JSON.parse(rawHistory);

            if (
                Array.isArray(parsed) &&
                parsed.every(
                    (item) => typeof item === "string"
                )
            ) {
                return parsed.slice(0, MAX_HISTORY);
            }

            return [];
        } catch {
            return [];
        }
    }, [rawHistory]);

    // ユーザーごとの検索履歴を保存
    const saveHistory = (next: string[]) => {
        if (!historyKey) return;

        try {
            window.localStorage.setItem(
                historyKey,
                JSON.stringify(
                    next.slice(0, MAX_HISTORY)
                )
            );

            window.dispatchEvent(
                new Event(HISTORY_EVENT)
            );
        } catch {
            // ストレージ利用不可の場合も処理を継続
        }
    };

    const searcher = useMemo(
        () => new PostSearcher(initialPosts),
        [initialPosts]
    );

    const hasSearched =
        submittedQuery !== "" ||
        selectedHobby !== null;

    const filteredPosts = useMemo(() => {
        if (!hasSearched) return [];

        return searcher.search(
            submittedQuery,
            selectedHobby ?? "すべて",
            sortBy
        );
    }, [
        searcher,
        submittedQuery,
        selectedHobby,
        sortBy,
        hasSearched,
    ]);

    const executeSearch = (targetQuery?: string) => {
        const keyword = (targetQuery ?? query).trim();

        if (targetQuery !== undefined) {
            setQuery(keyword);
        }

        setSubmittedQuery(keyword);

        if (keyword) {
            const next = [
                keyword,
                ...history.filter(
                    (item) => item !== keyword
                ),
            ].slice(0, MAX_HISTORY);

            saveHistory(next);
        }
    };

    const removeHistoryItem = (target: string) => {
        saveHistory(
            history.filter((item) => item !== target)
        );
    };

    const clearHistory = () => {
        saveHistory([]);
    };

    const resetFilters = () => {
        setQuery("");
        setSubmittedQuery("");
        setSelectedHobby(null);
        setSortBy("newest");
    };

    const hasActiveFilters =
        hasSearched || sortBy !== "newest";

    return {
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
    };
}