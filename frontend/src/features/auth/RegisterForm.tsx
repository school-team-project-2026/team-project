"use client";

import { useState, type SubmitEvent } from "react";
import Link from "next/link";

import GoogleAuthButton from "./GoogleAuthButton";

export default function RegisterForm() {
    const [displayName, setDisplayName] = useState("");
    const [loginId, setLoginId] = useState("");
    const [password, setPassword] = useState("");
    const [confirmPassword, setConfirmPassword] = useState("");
    const [isLoading, setIsLoading] = useState(false);
    const [error, setError] = useState("");

    const canSubmit =
        displayName.trim() !== "" &&
        loginId.trim() !== "" &&
        password !== "" &&
        password === confirmPassword;

    const handleSubmit = async (
        e: SubmitEvent<HTMLFormElement>
    ) => {
        e.preventDefault();

        if (!canSubmit || isLoading) {
            return;
        }

        setIsLoading(true);
        setError("");

        try {
            // API連携箇所
            throw new Error(
                "登録機能はまだ実装されていません。"
            );
        } catch (err) {
            setError(
                err instanceof Error
                    ? err.message
                    : "登録に失敗しました"
            );
        } finally {
            setIsLoading(false);
        }
    };

    const inputClassName =
        "min-h-11 w-full rounded-lg border border-zinc-300 px-3 py-3 text-base outline-none focus:border-green-500 sm:px-4 dark:border-zinc-600 dark:bg-zinc-900";

    return (
        <form
            onSubmit={handleSubmit}
            className="min-w-0 space-y-4 sm:space-y-5"
        >
            {/* ユーザー名 */}
            <div className="space-y-2">

                <label
                    htmlFor="displayName"
                    className="block text-sm font-medium"
                >
                    ユーザー名
                </label>

                <input
                    id="displayName"
                    type="text"
                    value={displayName}
                    onChange={(e) =>
                        setDisplayName(e.target.value)
                    }
                    placeholder="ユーザー名を入力"
                    autoComplete="nickname"
                    required
                    className={inputClassName}
                />

            </div>

            {/* ログインID */}
            <div className="space-y-2">

                <label
                    htmlFor="loginId"
                    className="block text-sm font-medium"
                >
                    ログインID
                </label>

                <input
                    id="loginId"
                    type="text"
                    value={loginId}
                    onChange={(e) =>
                        setLoginId(e.target.value)
                    }
                    placeholder="ログインIDを入力"
                    autoComplete="username"
                    autoCapitalize="none"
                    spellCheck={false}
                    required
                    className={inputClassName}
                />

            </div>

            {/* パスワード */}
            <div className="space-y-2">

                <label
                    htmlFor="password"
                    className="block text-sm font-medium"
                >
                    パスワード
                </label>

                <input
                    id="password"
                    type="password"
                    value={password}
                    onChange={(e) =>
                        setPassword(e.target.value)
                    }
                    placeholder="パスワードを作成"
                    autoComplete="new-password"
                    required
                    className={inputClassName}
                />

            </div>

            {/* パスワード確認 */}
            <div className="space-y-2">

                <label
                    htmlFor="confirmPassword"
                    className="block text-sm font-medium"
                >
                    パスワード（確認）
                </label>

                <input
                    id="confirmPassword"
                    type="password"
                    value={confirmPassword}
                    onChange={(e) =>
                        setConfirmPassword(e.target.value)
                    }
                    placeholder="パスワードを再入力"
                    autoComplete="new-password"
                    required
                    className={inputClassName}
                />

                {confirmPassword !== "" &&
                    password !== confirmPassword && (
                        <p
                            role="alert"
                            className="text-sm text-red-500"
                        >
                            パスワードが一致していません。
                        </p>
                    )}

            </div>

            {/* エラーメッセージ */}
            {error && (
                <div
                    role="alert"
                    className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-600 [overflow-wrap:anywhere] dark:border-red-900 dark:bg-red-950 dark:text-red-300"
                >
                    {error}
                </div>
            )}

            {/* 新規登録ボタン */}
            <button
                type="submit"
                disabled={!canSubmit || isLoading}
                className="min-h-11 w-full rounded-lg bg-green-600 py-3 font-medium text-white transition-colors hover:bg-green-700 disabled:cursor-not-allowed disabled:opacity-50"
            >
                {isLoading ? "登録中..." : "新規登録"}
            </button>

            {/* Google認証 */}
            <GoogleAuthButton mode="register" />

            {/* ログイン画面へのリンク */}
            <div className="text-center text-sm">

                <p className="text-zinc-500">
                    すでにアカウントをお持ちの方
                </p>

                <Link
                    href="/login"
                    className="mt-1 inline-flex min-h-11 items-center font-medium text-green-600 hover:underline"
                >
                    ログインはこちら
                </Link>

            </div>
        </form>
    );
}