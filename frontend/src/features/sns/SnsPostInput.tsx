"use client";

import { useState } from "react";

type SnsPostInputProps = {
    onPost: (hobby: string, content: string) => void;
};

export default function SnsPostInput({ onPost }: SnsPostInputProps) {
    const [hobby, setHobby] = useState("");
    const [content, setContent] = useState("");

    const handleSubmit = () => {
        if (!hobby.trim() || !content.trim()) return;

        onPost(hobby.trim(), content.trim());

        setHobby("");
        setContent("");
    };

    return (
        <section className="rounded-xl border border-gray-200 bg-white p-5 shadow-sm">

            <h2 className="mb-4 text-lg font-semibold text-gray-900">
                匿名で投稿する
            </h2>

            <div className="space-y-4">

                <input
                    type="text"
                    value={hobby}
                    onChange={(e) => setHobby(e.target.value)}
                    placeholder="趣味の名前"
                    maxLength={50}
                    className="w-full rounded-lg border border-gray-300 p-3 text-gray-900"
                />

                <textarea 
                    value={content}
                    onChange={(e) => setContent(e.target.value)}
                    placeholder="あなたの趣味について共有しよう"
                    maxLength={500}
                    rows={4}
                    className="w-full resize-none rounded-lg border border-gray-300 p-3 text-gray-900"
                />

                <div className="flex items-center justify-between">
                    
                    <span className="text-xs text-gray-500">
                        {content.length} / 500文字
                    </span>

                    <button
                        type="button"
                        disabled={!hobby.trim() || !content.trim()}
                        onClick={handleSubmit}
                        className="rounded-lg bg-green-700 px-6 py-2 font-medium text-white hover:bg-green-800 disabled:cursor-not allowed disabled:opabity-50"
                    >
                        投稿する
                    </button>
                </div>
            </div>
        </section>
    )
}