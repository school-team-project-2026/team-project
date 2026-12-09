import type { InterestItemCreate } from "./types";

export const INTEREST_LIMITS = {
    name: 200,
    category: 50,
    comment: 1000,
}as const;

export function validateInterestItem(
    data: InterestItemCreate
): string | null {
    const name = data.name.trim();
    const category = data.category.trim();
    const comment = data.comment?.trim() ?? "";

    if (!name) {
        return "趣味名を入力してください。";
    }

    if (Array.from(name).length > INTEREST_LIMITS.name) {
        return "趣味名は200文字いないで入力してください。";
    }

    if (!category) {
        return "カテゴリを入力してください。";
    }

    if(Array.from(category).length > INTEREST_LIMITS.category) {
        return "カテゴリは50文字以内で入力してください。";
    }

    if (Array.from(comment).length > INTEREST_LIMITS.comment) {
        return "好きな理由は1000文字以内で入力してください。";
    }

    if([name, category, comment].some(
        (value) => value.includes("\0")
    )) {
        return "使用できない文字が含まれています。";
    }

    return null;
}

export function normalizeInterestItem(
    data: InterestItemCreate
): InterestItemCreate {
    return {
        name: data.name.trim(),
        category: data.category.trim(),
        comment: data.comment?.trim() || null,
    };
}