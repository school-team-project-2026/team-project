"use client"

import { useState } from "react";
import type { SubmitEvent } from "react";
import Link from "next/link";
import GoogleAuthButton from "./GoogleAuthButton";
import PasswordInput from "./PasswordInput";

export default function LoginForm() {
    const [loginId, setLoginId] = useState("");
    const [password, setPassword] = useState("");
    const [isLoading, setIsLoading] = useState(false);
    const [error, setError] = useState("");

    const handleSubmit = async(e: SubmitEvent<HTMLFormElement>) => {
        e.preventDefault();

        if (!loginId.trim() || !password || isLoading) {
            return;
        }

        setIsLoading(true);
        setError("");

        try {
            //API連携
            throw new Error("ログイン機能はまだ実装されていません。");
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
        <form onSubmit={handleSubmit} className="space-y-5">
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
                    required
                    className="w-full rounded-lg border border-zinc-300 px-4 py-3 text-sm outline-none focus:border-green-500 dark:border-zinc-600 dark:bg-zinc-900"
                />
            </div>

            <PasswordInput
                id="password"
                label="パスワード"
                value={password}
                onChange={setPassword}
                placeholder="パスワードを入力"
                autoComplete="current-password"
            />

            {error && (
                <div
                    role="alert"
                    className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-600 dark:border-red-900 dark:bg-red-950 dark:text-red-300"
                >
                    {error}
                </div>
            )}

            <button
                type="submit"
                disabled={!loginId.trim() || !password || isLoading}
                className="w-full rounded-lg bg-green-600 py-3 font-medium text-white transition-colors hover:bg-green-700 deisbled:cursor-not-allowed disabled:opacity-50"
            >
                {isLoading ? "ログイン中..." : "ログイン"}
            </button>

            <GoogleAuthButton mode="login" />

            <div className="text-center text-sm">
                <p className="text-zinc-500">
                    アカウントをお持ち出ない方
                </p>

                <Link
                    href="/register"
                    className="mt-2 inline-block font-medium text-green-600 hover:underline"
                >
                    新規登録はこちら
                </Link>
            </div>
        </form>
    )
}
