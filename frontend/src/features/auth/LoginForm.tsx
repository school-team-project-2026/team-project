"use client";

import { useState, type SubmitEvent } from "react";
import Link from "next/link";

import GoogleAuthButton from "./GoogleAuthButton";
import PasswordInput from "./PasswordInput";

export default function LoginForm() {
    const [loginId, setLoginId] = useState("");
    const [password, setPassword] = useState("");
    const [isLoading, setIsLoading] = useState(false);
    const [error, setError] = useState("");

    const handleSubmit = async (
        e: SubmitEvent<HTMLFormElement>
    ) => {
        e.preventDefault();

        if (!loginId.trim() || !password || isLoading) {
            return;
        }

        setIsLoading(true);
        setError("");

        try {
            // API連携箇所
            throw new Error(
                "ログイン機能はまだ実装されていません。"
            );
        } catch (err) {
            setError(
                err instanceof Error
                    ? err.message
                    : "ログインに失敗しました"
            );
        } finally {
            setIsLoading(false);
        }
    };

    return (
        <form
            onSubmit={handleSubmit}
            className="min-w-0 space-y-4 sm:space-y-5"
        >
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
                    onChange={(e) => setLoginId(e.target.value)}
                    placeholder="ログインIDを入力"
                    autoComplete="username"
                    autoCapitalize="none"
                    spellCheck={false}
                    required
                    className="min-h-11 w-full rounded-lg border border-zinc-300 px-3 py-3 text-base outline-none focus:border-green-500 sm:px-4 dark:border-zinc-600 dark:bg-zinc-900"
                />

            </div>

            {/* パスワード */}
            <PasswordInput
                id="password"
                label="パスワード"
                value={password}
                onChange={setPassword}
                placeholder="パスワードを入力"
                autoComplete="current-password"
            />

            {/* エラーメッセージ */}
            {error && (
                <div
                    role="alert"
                    className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-600 [overflow-wrap:anywhere] dark:border-red-900 dark:bg-red-950 dark:text-red-300"
                >
                    {error}
                </div>
            )}

            {/* ログインボタン */}
            <button
                type="submit"
                disabled={
                    !loginId.trim() ||
                    !password ||
                    isLoading
                }
                className="min-h-11 w-full rounded-lg bg-green-600 py-3 font-medium text-white transition-colors hover:bg-green-700 disabled:cursor-not-allowed disabled:opacity-50"
            >
                {isLoading
                    ? "ログイン中..."
                    : "ログイン"}
            </button>

            {/* Google認証 */}
            <GoogleAuthButton mode="login" />

            {/* 新規登録画面へのリンク */}
            <div className="text-center text-sm">

                <p className="text-zinc-500">
                    アカウントをお持ちでない方
                </p>

                <Link
                    href="/register"
                    className="mt-1 inline-flex min-h-11 items-center font-medium text-green-600 hover:underline"
                >
                    新規登録はこちら
                </Link>

            </div>
        </form>
    );
}