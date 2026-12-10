"use client";

import {
    createContext,
    useContext,
    useState,
    useEffect,
    useCallback,
    type ReactNode,
} from "react";

import type { User, AuthContextType } from "./types";
import { getCurrentUser, logout as logoutApi } from "./api";

const AuthContext = createContext<AuthContextType | null>(null);

export function AuthProvider({
    children,
}: {
    children: ReactNode;
}) {
    const [user, setUser] = useState<User | null>(null);
    const [isLoading, setIsLoading] = useState(true);
    const [error, setError] = useState("");

    const refreshUser = useCallback(async () => {
        setIsLoading(true);
        setError("");

        try {
            const currentUser = await getCurrentUser();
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

    useEffect(() => {
        let cancelled = false;

        const initializeAuth = async () => {
            try {
                const currentUser = await getCurrentUser();

                if(!cancelled) {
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
                if(!cancelled) {
                    setIsLoading(false);
                }
            }
        };
        
        void initializeAuth();

        return () => {
            cancelled = true;
        };
    }, []);

    const logout = useCallback(async () => {
        setIsLoading(true);
        setError("");

        try {
            await logoutApi();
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

export function useAuth() {
    const context = useContext(AuthContext);

    if (!context) {
        throw new Error(
            "useAuth must be used within AuthProvider"
        );
    }

    return context;
}