export function validateDisplayName(displayName: string): string {
    const name = displayName.trim();

    if (!name) {
        return "ユーザー名を入力してください。";
    }

    if (name.length > 30) {
        return "ユーザー名は30文字以内で入力してください。";
    }

    return "";
}

export function validatePassword(password:string): string {
    if (!password) {
        return "パスワードを入力してください。";
    }

    return "";
}

export function validateConfirmPassword(
    password: string,
    confirmPassword: string
): string {
    if(!confirmPassword) {
        return "確認用パスワードを入力してください。";
    }

    if (password !== confirmPassword) {
        return "パスワードが一致していません。";
    }

    return "";
}