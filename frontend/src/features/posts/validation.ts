export const HOBBY_LABEL_MAX_LENGTH = 50;

export const POST_CONTENT_MAX_LENGTH = 500;

export function validateHobbyLabel(
    hobbyLabel: string
): string | null {
    const trimmed = hobbyLabel.trim();

    if (!trimmed) {
        return "趣味の名前を入力してください。";
    }

    if (trimmed.length > HOBBY_LABEL_MAX_LENGTH) {
        return "趣味の名前は50文字以内で入力してください。";
    }

    return null;
}

export function validatePostContent(
    content: string
): string | null {
    const trimmed = content.trim();

    if (!trimmed) {
        return "投稿本文を入力してください。";
    }

    if (trimmed.length > POST_CONTENT_MAX_LENGTH) {
        return "投稿本文は500文字以内で入力してください。";
    }

    return null;
}

export function validatePost(
    hobbyLabel: string,
    content: string
): string | null {
    return (
        validateHobbyLabel(hobbyLabel) ??
        validatePostContent(content)
    );
}