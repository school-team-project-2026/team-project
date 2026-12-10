"use client";

import { useState, useEffect, useCallback } from "react";

import type {
    InterestItem,
    InterestItemCreate,
}from "./types";

import {
    getInterestItems,
    createInterestItem,
    updateInterestItem,
    deleteInterestItem,
} from "./api";

import {
    validateInterestItem,
    normalizeInterestItem,
} from "./validation";

export function useInterestItems() {
    const [items, setItems] = useState<InterestItem[]>([]);
    const [isLoading, setIsLoading] = useState(true);
    const [isSubmitting, setIsSubmitting] = useState(false);
    const [error, setError] = useState("");

    const refreshItems = useCallback(async () => {
        setIsLoading (true);
        setError("");

        try {
            const data = await getInterestItems();
            setItems(data);
        } catch (err) {
            setError(
                err instanceof Error
                    ? err.message
                    : "趣味の一覧の取得に失敗しました。"
            );
        } finally {
            setIsLoading(false);
        }
    }, []);

    useEffect(() => {
        let cancelled = false;

        const initializeItems = async () => {
            try {
                const data = await getInterestItems();

                if (!cancelled) {
                    setItems(data);
                }
            }catch (err) {
                if (!cancelled) {
                    setError(
                        err instanceof Error
                            ?err.message
                            : "趣味の一覧の取得に失敗しました。"
                    );
                }
            }finally {
                if(!cancelled) {
                    setIsLoading(false);
                }
            }
        };

        void initializeItems();

        return () => {
            cancelled = true;
        };
    }, []);

    const addItem = async (
        input: InterestItemCreate
    ): Promise<boolean> => {
        if (isSubmitting || isLoading) return false;

        const data = normalizeInterestItem(input);
        const validationError = validateInterestItem(data);

        if(validationError) {
            setError(validationError);
            return false;
        }

        setIsSubmitting(true);
        setError("");

        try {
            const newItem = await createInterestItem(data);

            setItems((prev) => [newItem, ...prev]);

            return true;
        } catch (err) {
            setError(
                err instanceof Error
                    ? err.message
                    : "趣味の登録に失敗しました。"
            );

            return false;
        }finally {
            setIsSubmitting(false)
        }
    };

    const editItem = async (
        id:number,
        input: InterestItemCreate
    ): Promise<boolean> => {
        if (isSubmitting || isLoading) return false;

        const data = normalizeInterestItem(input);
        const validationError = validateInterestItem(data);

        if (validationError) {
            setError(validationError);
            return false;
        }

        setIsSubmitting(true);
        setError("");

        try {
            const updatedItem = await updateInterestItem(id,data);

            setItems((prev) =>
                prev.map((item) =>
                    item.id === id ? updatedItem : item
                )
            );

            return true;
        }catch (err) {
            setError(
                err instanceof Error
                    ? err.message
                    : "趣味の更新に失敗しました。"
            );

            return false;
        } finally {
            setIsSubmitting(false);
        }
    };

    const removeItem = async (
        id: number
    ): Promise<boolean> => {
        if (isSubmitting || isLoading) return false;

        setIsSubmitting(true);
        setError("");

        try {
            await deleteInterestItem(id);

            setItems((prev) =>
                prev.filter((item) => item.id !== id)
            );

            return true;
        } catch (err) {
            setError(
                err instanceof Error
                    ? err.message
                    : "趣味の削除に失敗しました。"
            );

            return false;
        } finally {
            setIsSubmitting(false);
        }
    };

    return {
        items,
        isLoading,
        isSubmitting,
        error,
        refreshItems,
        addItem,
        editItem,
        removeItem,
    };
}