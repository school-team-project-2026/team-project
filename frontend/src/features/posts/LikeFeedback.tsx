"use client";

import { usePosts } from "./PostProvider";

export default function LikeFeedback() {
    const { isLiking, likeError } = usePosts();

    return (
        <>
            {isLiking && (
                <p
                    role="status"
                    className="text-sm text-zinc-500"
                >
                    いいねを更新しています...
                </p>
            )}

            {likeError && (
                <div
                    role="alert"
                    className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-600 dark:border-red-900 dark:bg-red-950 dark:text-red-400"
                >
                    {likeError}
                </div>
            )}
        </>
    );
}