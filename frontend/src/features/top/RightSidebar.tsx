"use client";

import Link from "next/link";

import { usePosts } from "@/features/posts/PostProvider";

import {
    useInterestItems,
} from "@/features/interests/useInterestItems";

export default function RightSidebar() {
    const {
        posts,
        isLoading: isPostsLoading,
        error: postsError,
    } = usePosts();

    const {
        items: interests,
        isLoading: isInterestsLoading,
        error: interestsError,
    } = useInterestItems();

    // 趣味カテゴリごとの投稿件数を集計
    const hobbyCounts = new Map<string, number>();

    for (const post of posts) {
        const hobby = post.hobby_label;

        hobbyCounts.set(
            hobby,
            (hobbyCounts.get(hobby) ?? 0) + 1
        );
    }

    // 投稿件数が多い順に最大5件表示
    const trends = Array.from(
        hobbyCounts.entries()
    )
        .map(([name, count]) => ({
            name,
            count,
        }))
        .sort(
            (a, b) =>
                b.count - a.count ||
                a.name.localeCompare(b.name, "ja")
        )
        .slice(0, 5);

    return (
        <aside className="min-w-0 space-y-4">

            {/* 投稿カテゴリ */}
            <section className="rounded-xl bg-white p-5 shadow-sm dark:bg-zinc-800">

                <h2 className="mb-2 font-bold text-gray-900 dark:text-zinc-100">
                    投稿の趣味カテゴリ
                </h2>

                <p className="mb-4 text-xs text-zinc-500">
                    現在取得済みの投稿を集計しています。
                </p>

                {isPostsLoading ? (
                    <p
                        role="status"
                        className="text-sm text-zinc-500"
                    >
                        投稿を取得しています...
                    </p>
                ) : postsError ? (
                    <p
                        role="alert"
                        className="text-sm text-red-500"
                    >
                        投稿情報を取得できませんでした。
                    </p>
                ) : trends.length === 0 ? (
                    <p className="text-sm text-zinc-500">
                        まだ投稿がありません。
                    </p>
                ) : (
                    <div className="space-y-3">
                        {trends.map((trend) => (
                            <div
                                key={trend.name}
                                className="flex items-center justify-between gap-3"
                            >
                                <Link
                                    href={`/search?query=${encodeURIComponent(
                                        trend.name
                                    )}`}
                                    className="min-w-0 break-words text-sm text-gray-700 hover:text-indigo-600 hover:underline dark:text-zinc-300"
                                >
                                    #{trend.name}
                                </Link>

                                <span className="shrink-0 text-xs text-gray-400">
                                    {trend.count}件
                                </span>
                            </div>
                        ))}
                    </div>
                )}
            </section>

            {/* 登録済みの趣味 */}
            <section className="rounded-xl bg-white p-5 shadow-sm dark:bg-zinc-800">

                <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                    <h2 className="font-bold text-gray-900 dark:text-zinc-100">
                        マイ趣味
                    </h2>

                    <Link
                        href="/abstraction/interests"
                        className="text-xs font-medium text-green-600 hover:underline dark:text-green-400"
                    >
                        管理する
                    </Link>
                </div>

                {isInterestsLoading ? (
                    <p
                        role="status"
                        className="text-sm text-zinc-500"
                    >
                        趣味を取得しています...
                    </p>
                ) : interestsError ? (
                    <p
                        role="alert"
                        className="text-sm text-red-500"
                    >
                        趣味情報を取得できませんでした。
                    </p>
                ) : interests.length === 0 ? (
                    <div className="space-y-3">
                        <p className="text-sm text-zinc-500">
                            趣味が登録されていません。
                        </p>

                        <Link
                            href="/abstraction/interests"
                            className="inline-flex rounded-lg bg-green-600 px-3 py-2 text-sm text-white hover:bg-green-700"
                        >
                            趣味を登録する
                        </Link>
                    </div>
                ) : (
                    <>
                        <div className="flex flex-wrap gap-2">
                            {interests.slice(0, 5).map((item) => (
                                <span
                                    key={item.id}
                                    className="max-w-full break-words rounded-full bg-indigo-50 px-3 py-1 text-sm text-indigo-600 dark:bg-indigo-950 dark:text-indigo-300"
                                >
                                    {item.name}
                                </span>
                            ))}
                        </div>

                        <p className="mt-3 text-xs text-zinc-500">
                            {interests.length}件登録済み
                        </p>
                    </>
                )}
            </section>

        </aside>
    );
}