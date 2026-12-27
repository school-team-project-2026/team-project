"use client";

import Image from "next/image";

import {
    BiHeart,
    BiSolidHeart,
    BiComment,
    BiShare,
} from "react-icons/bi";

import type { Post } from "@/features/posts/types";

type PostCardProps = {
    post: Post;
    isLiked?: boolean;
    onLike?: (id: string) => void;
    onDelete?: (id: string) => void;
    onEdit?: (id: string) => void;
    disabled?: boolean;
};

function PostCard({
    post,
    isLiked = post.is_liked,
    onLike,
    onDelete,
    onEdit,
    disabled = false,
}: PostCardProps) {
    const sharedRecommendation =
        post.shared_recommendation;

    return (
        <article className="w-full min-w-0 rounded-xl border border-gray-200 bg-white p-3 shadow-sm sm:p-5">

            {/* 趣味カテゴリ */}
            <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
                <span className="max-w-full rounded-full bg-indigo-100 px-3 py-1 text-sm font-medium text-indigo-600 [overflow-wrap:anywhere]">
                    #{post.hobby_label}
                </span>

                <div className="flex flex-wrap items-center gap-2 sm:gap-3">
                    <span className="text-xs text-gray-400">
                        匿名投稿
                    </span>

                    {/* 編集ボタン */}
                    {post.is_mine && onEdit && (
                        <button
                            type="button"
                            onClick={() => onEdit(post.id)}
                            disabled={disabled}
                            className="rounded-lg border border-zinc-300 px-3 py-1 text-xs text-zinc-600 hover:bg-zinc-100 disabled:cursor-not-allowed disabled:opacity-50"
                        >
                            編集
                        </button>
                    )}

                    {/* 削除ボタン */}
                    {post.is_mine && onDelete && (
                        <button
                            type="button"
                            onClick={() => onDelete(post.id)}
                            disabled={disabled}
                            className="rounded-lg border border-red-300 px-3 py-1 text-xs text-red-600 hover:bg-red-50 disabled:cursor-not-allowed disabled:opacity-50"
                        >
                            削除
                        </button>
                    )}
                </div>
            </div>

            {/* 投稿本文 */}
            <p className="mb-4 whitespace-pre-wrap text-sm leading-relaxed text-gray-700 [overflow-wrap:anywhere] sm:text-base">
    {post.content}
</p>

            {/* 推薦共有情報 */}
            {sharedRecommendation && (
                <div className="mb-4 min-w-0 space-y-2 rounded-xl border border-green-200 bg-green-50 p-3 sm:p-4">
                    <div className="flex items-center gap-2 text-green-700">
                        <BiShare size={18} />

                        <span className="text-xs font-medium">
                            推薦結果の共有
                        </span>
                    </div>

                    <h3 className="break-words text-lg font-bold text-green-900">
                        {sharedRecommendation.name}
                    </h3>

                    <p className="break-words text-sm text-green-700">
                        {sharedRecommendation.domain}
                    </p>
                </div>
            )}

            {/* 投稿画像 */}
            {post.imageUrl && (
                <div className="relative mb-4 aspect-video w-full overflow-hidden rounded-lg">
                    <Image
                        src={post.imageUrl}
                        alt={`${post.hobby_label}の画像`}
                        fill
                        sizes="(max-width: 768px) 100vw, 672px"
                        className="object-cover"
                    />
                </div>
            )}

            {/* いいね・コメント・シェア */}
            <div className="flex items-center gap-5 border-t border-gray-100 pt-3">
                <button
                    type="button"
                    onClick={() => onLike?.(post.id)}
                    disabled={disabled || !onLike}
                    aria-pressed={isLiked}
                    className={`flex items-center gap-2 hover:text-red-500 disabled:cursor-not-allowed disabled:opacity-50 min-h-11 min-w-11${
                        isLiked
                            ? "text-red-500"
                            : "text-gray-500"
                    }`}
                    aria-label={
                        isLiked
                            ? "いいねを解除"
                            : "いいね"
                    }
                >
                    {isLiked ? (
                        <BiSolidHeart size={20} />
                    ) : (
                        <BiHeart size={20} />
                    )}

                    <span className="text-sm">
                        {post.like_count}
                    </span>
                </button>

                <button
                    type="button"
                    className="text-gray-500 hover:text-indigo-500 min-h-11 min-w-11 flex items-center justify-center"
                    aria-label="コメント"
                >
                    <BiComment size={20} />
                </button>

                <button
                    type="button"
                    className="ml-auto text-gray-500 hover:text-indigo-500 min-h-11 min-w-11 flex items-center justify-center"
                    aria-label="シェア"
                >
                    <BiShare size={20} />
                </button>
            </div>
        </article>
    );
}

export default PostCard;