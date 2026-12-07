"use client";

import { useState } from "react";
import SnsTimeline from "./SnsTimeline";
import { usePosts } from "@/features/posts/PostProvider";
import PostForm from "../posts/PostForm";
import type { SortOption } from "@/features/posts/types";
import {
    getLikeCount,
    getHobbies,
    sortPosts,
    filterPostsByHobby,
} from "@/features/posts/utils";

export default function SnsFeed() {
    const [sortBy, setSortBy] = useState<SortOption>("newest");
    const [selectedHobby, setSelectedHobby] = useState("すべて");
    const {
        posts,
        likedPostIds,
        addPost,
        toggleLike,
    } = usePosts();

    const hobbies = ["すべて", ...getHobbies(posts)];

    const filteredPosts = filterPostsByHobby(
        posts,
        selectedHobby
    );

    const sortedPosts = sortPosts(
        filteredPosts.map((post) => ({
            ...post,
            likes: getLikeCount(post, likedPostIds),
        })),
        sortBy
    );

    return (
        <div className="space-y-6">
            <PostForm onPost={addPost} />
            <div className="flex gap-2">
                <button
                    type="button"
                    onClick={() => setSortBy("newest")}
                    className={`rounded-lg px-4 py-2 text-sm ${
                        sortBy === "newest"
                            ? "bg-green-700 text-white"
                            : "bg-gray-100 text-gray-600"
                    }`}
                >
                    新着順
                </button>

                <button
                    type="button"
                    onClick={() => setSortBy("likes")}
                    className={`rounded-lg px-4 py-2 text-sm ${
                        sortBy === "likes"
                            ? "bg-green-700 text-white"
                            : "bg-gray-100 text-gray-600"
                    }`}
                >
                    人気順
                </button>
            </div>

            <div className="flex flex-wrap gap-2">
                {hobbies.map((hobby) => (
                    <button
                        key={hobby}
                        type="button"
                        onClick={() => setSelectedHobby(hobby)}
                        className={`rounded-full px-4 py-2 text-sm ${
                            selectedHobby === hobby
                                ? "bg-indigo-600 text-white"
                                : "bg-gray-100 text-gray-600 hover:bg-gray-200"
                        }`}
                    >
                        {hobby}
                    </button>
                ))}
            </div>
            
            <SnsTimeline 
                posts={sortedPosts}
                likedPostIds={likedPostIds}
                onLike={toggleLike}
            />
        </div>
    );

}