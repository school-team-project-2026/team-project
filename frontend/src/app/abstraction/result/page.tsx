"use client";

import { useSyncExternalStore, useEffect } from "react";
import { useRouter } from "next/navigation";
import type { RecommendationResponse } from "@/features/abstraction/types";
import AnalysisResult from "@/features/abstraction/AnalysisResult";

type StoredResult = {
    historyId?: string;
    hobby: string;
    reason: string;
    result: RecommendationResponse;
};

function subscribe() {
    return () => {};
}

function getSnapshot() {
    return sessionStorage.getItem("abstractionResult");
}

function getServerSnapshot() {
    return null;
}

export default function AbstractionResultPage() {
    const router = useRouter();

    const stored = useSyncExternalStore(
        subscribe,
        getSnapshot,
        getServerSnapshot
    );

    let data: StoredResult | null = null;

    if (stored) {
        try {
            data = JSON.parse(stored);
        }catch {
            data = null;
        }
    }

    useEffect(() => {
        if(!data) {
            router.replace("/abstraction");
        }
    }, [data, router]);

    if(!data) {
        return <p>読み込み中...</p>;
    }

    return (
        <div className="mx-auto mt-8 max-w-3xl">
            <AnalysisResult 
                key={data.historyId}
                result={data.result}
                historyId={data.historyId} 
            />

            <button
                onClick={() => router.push("/abstraction")}
                className="mt-6 w-full rounded-xl border border-zinc-300 px-4 py-3 transition hover:bg-zinc-100 dark:border-zinc-700 dark:hover:bg-zinc-800"
            >
                もう一度分析する
            </button>
        </div>
    );
}