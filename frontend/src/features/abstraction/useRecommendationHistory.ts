"use client";

import {
    useState,
    useEffect,
    useCallback,
} from "react";

import type { RecommendationHistory } from "./types";

import {
    getRecommendationHistories,
    deleteRecommendationHistory,
}from "./api";

const PAGE_SIZE = 20;

export function useRecommendationHistory() {
    const [histories, setHistories] = useState<RecommendationHistory[]>([]);

    const [isLoading, setIsLoading] = useState(true);

    const [isDeleting, setIsDeleting] = useState(false);

    const [error, setError] = useState("");

    const [page, setPage ] = useState(1);

    const [hasNextPage, setHasNextPage] = useState(false);

    const [refreshKey, setRefreshKey] = useState(0);

    useEffect(() => {
        let cancelled = false;

        const loadHistories = async () => {
            try {
                const offset = (page - 1) * PAGE_SIZE;

                const data = await getRecommendationHistories(
                    PAGE_SIZE + 1,
                    offset
                );

                if (cancelled) return;

                setHasNextPage(data.length > PAGE_SIZE);

                setHistories(data.slice(0, PAGE_SIZE));

            }catch (err) {
                if (cancelled) return;

                setError(
                    err instanceof Error
                        ? err.message
                        : "推薦履歴の取得に失敗しました。"
                );

                setHistories([]);
                setHasNextPage(false);
            }finally {
                if (!cancelled) {
                    setIsLoading(false);
                }
            }
        };

        void loadHistories();

        return () => {
            cancelled = true;
        };
    }, [page, refreshKey]);

    const nextPage = () => {
        if (!hasNextPage || isLoading || isDeleting) {
            return;
        }

        setError("");
        setIsLoading(true);
        setPage((prev) => prev + 1);
    };

    const previousPage = () => {
        if (page <= 1 || isLoading || isDeleting) {
            return;
        }

        setError("");
        setIsLoading(true);
        setPage((prev) => prev -1);
    };

    const refreshHistories = useCallback(() => {
        if (isLoading || isDeleting) return;

        setError("");
        setIsLoading(true);
        setRefreshKey((prev) => prev + 1);
    }, [isLoading, isDeleting]);

    const removeHistory = async (
        id: string
    ): Promise<boolean> => {
        if (isDeleting || isLoading) {
            return false;
        }

        setIsDeleting(true);
        setError("");

        try {
            await deleteRecommendationHistory(id);

            setIsLoading(true);

            if (histories.length === 1 && page > 1) {
                setPage((prev) => prev - 1);
            } else {
                setRefreshKey((prev) => prev + 1);
            }

            return true;
        }catch (err) {
            setError(
                err instanceof Error
                    ? err.message
                    :"推薦履歴の削除に失敗しました。"
            );

            return false;
        }finally {
            setIsDeleting(false);
        }
    };

    return {
        histories,
        isLoading,
        isDeleting,
        error,
        page,
        hasNextPage,
        nextPage,
        previousPage,
        refreshHistories,
        removeHistory,
    };
}