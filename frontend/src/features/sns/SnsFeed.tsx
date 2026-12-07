"use client";

import { useState } from "react";
import type { Post } from "@/features/posts/types";
import { mockPosts }from "../posts/mockPosts";
import SnsPostInput from "./SnsPostInput";
import SnsTimeline from "./SnsTimeline";

type SortOption = "newest" | "popular";

export default function SnsFeed() {
    const [posts, setPosts] = useState<Post[]>(mockPosts);
    const [likedPostIds, setLikedPostIds] = useState<number[]>([]);
    const [sortBy, setSortBy] = useState<SortOption>("newest");
    const [selectedHobby, setSelectedHobby] = useState("すべて");

    const handleAddPost = (hobby: string, content: string) => {
        const newPost: Post = {
            id: Date.now(),
            hobby: hobby,
            content: content,
            likes: 0,
            createdAt: new Date(),
        };

        setPosts((prevPosts) => [newPost, ...prevPosts]);
    }

    const handleLike = (id: number) => {
        setLikedPostIds((prev) =>
            prev.includes(id)
            ? prev.filter((postId) => postId !== id)
            : [...prev, id]
        );
    };

    const hobbies = [
        "すべて",
        ...new Set(posts.map((post) => post.hobby)),
    ];

    const filteredPosts = posts.filter((post) => {
        return selectedHobby === "すべて" ||
            post.hobby === selectedHobby;
    })

    const sortedPosts = [...filteredPosts].sort((a,b) => {
        if(sortBy === "popular") {
            const likesA = a.likes + (likedPostIds.includes(a.id) ? 1 : 0);
            const likesB = b.likes + (likedPostIds.includes(b.id) ? 1 : 0);

            return likesB - likesA;
        }

        return b.id - a.id;
    })

    return (
        <div className="space-y-6">
            <SnsPostInput onPost={handleAddPost} />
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
                    onClick={() => setSortBy("popular")}
                    className={`rounded-lg px-4 py-2 text-sm ${
                        sortBy === "popular"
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
                onLike={handleLike}
            />
        </div>
    );

}