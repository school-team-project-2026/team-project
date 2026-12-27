import type { Post } from "./types";

export const mockPosts: Post[] = [
    {
        id: "1",
        content: "今日は散歩しながら写真を撮りました。",
        hobby_label: "写真撮影",
        created_at: "2026-12-03T10:00:00Z",
        updated_at: "2026-12-03T10:00:00Z",
        is_mine: false,
        like_count: 12,
        is_liked: false,
        shared_recommendation: null,
    },
    {
        id: "2",
        content: "最近ミステリー小説にはまっています。",
        hobby_label: "読書",
        created_at: "2026-12-02T10:00:00Z",
        updated_at: "2026-12-02T10:00:00Z",
        is_mine: false,
        like_count: 12,
        is_liked: false,
        shared_recommendation: null,
    },
    {
        id: "3",
        content: "休日に新しい料理に挑戦しました。",
        hobby_label: "料理",
        created_at: "2026-12-01T10:00:00Z",
        updated_at: "2026-12-01T10:00:00Z",
        is_mine: false,
        like_count: 12,
        is_liked: false,
        shared_recommendation: null,
    },
];