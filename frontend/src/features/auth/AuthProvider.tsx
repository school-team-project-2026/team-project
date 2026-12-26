"use client";

import {
    createContext,
    useContext,
    useState,
    useEffect,
    useCallback,
    type ReactNode,
} from "react";

import type {
    User,
    AuthContextType,
} from "./types";

import {
    getCurrentUser,
    logout as logoutApi,
} from "./api";

const AuthContext =
    createContext<AuthContextType | null>(null);

// 旧方式で保存された分析結果を削除
function clearLegacyAbstractionResult(): void {
    try {
        window.sessionStorage.removeItem(
            "abstractionResult"
        );
    } catch {
        // ストレージを利用できない場合も
        // 認証処理は継続する
    }
}

export function AuthProvider({
    children,
}: {
    children: ReactNode;
}) {
    const [user, setUser] =
        useState<User | null>(null);

    const [isLoading, setIsLoading] =
        useState(true);

    const [error, setError] =
        useState("");

    // ユーザー情報の再取得
    const refreshUser = useCallback(async () => {
        setIsLoading(true);
        setError("");

        try {
            const currentUser =
                await getCurrentUser();

            setUser(currentUser);
        } catch (err) {
            setUser(null);

            setError(
                err instanceof Error
                    ? err.message
                    : "ユーザー情報の取得に失敗しました。"
            );
        } finally {
            setIsLoading(false);
        }
    }, []);

    // 初回認証確認
    useEffect(() => {
        // 旧分析結果を削除
        clearLegacyAbstractionResult();

        let cancelled = false;

        const initializeAuth = async () => {
            try {
                const currentUser =
                    await getCurrentUser();

                if (!cancelled) {
                    setUser(currentUser);
                }
            } catch (err) {
                if (!cancelled) {
                    setUser(null);

                    setError(
                        err instanceof Error
                            ? err.message
                            : "ユーザー情報の取得に失敗しました。"
                    );
                }
            } finally {
                if (!cancelled) {
                    setIsLoading(false);
                }
            }
        };

        void initializeAuth();

        return () => {
            cancelled = true;
        };
    }, []);

    // ログアウト処理
    const logout = useCallback(async () => {
        setIsLoading(true);
        setError("");

        try {
            await logoutApi();

            // 旧分析結果を削除
            clearLegacyAbstractionResult();

            setUser(null);
        } catch (err) {
            setError(
                err instanceof Error
                    ? err.message
                    : "ログアウトに失敗しました。"
            );
        } finally {
            setIsLoading(false);
        }
    }, []);

    return (
        <AuthContext.Provider
            value={{
                user,
                isLoading,
                isAuthenticated: user !== null,
                error,
                refreshUser,
                logout,
            }}
        >
            {children}
        </AuthContext.Provider>
    );
}

// 認証Contextの取得
export function useAuth() {
    const context = useContext(AuthContext);

    if (!context) {
        throw new Error(
            "useAuth must be used within AuthProvider"
        );
    }

    return context;
}