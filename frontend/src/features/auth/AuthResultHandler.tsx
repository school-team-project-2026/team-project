"use client";

import { useEffect } from "react";
import { useSearchParams, useRouter } from "next/navigation";

import { AUTH_MESSAGES, isAuthResult } from "./authMessages";

export default function AuthResultHandler() {
    const searchParams = useSearchParams();
    const router = useRouter();

    const authResult = searchParams.get("auth");

    useEffect(() => {
        if (authResult !== "success") return;

        const timer = window.setTimeout(() => {
            const url = new URL(window.location.href);

            if (url.searchParams.get("auth") !== "success") return;

            url.searchParams.delete("auth");

            router.replace(
                `${url.pathname}${url.search}${url.hash}`,
                { scroll: false }
            );
        }, 3000);

        return () => {
            window.clearTimeout(timer);
        };
    }, [authResult, router]);

    if (!authResult || !isAuthResult(authResult)) {
        return null;
    }

    const isSuccess = authResult === "success";

    return (
        <div
            role={isSuccess ? "status" : "alert"}
            className={`mb-4 rounded-lg border p-4 text-sm ${
                isSuccess
                    ? "border-green-200 bg-green-50 text-green-700 dark:border-green-900 dark:bg-green-950 dark:text-green-300"
                    : "border-red-200 bg-red-50 text-red-700 dark:border-red-900 dark:bg-red-950 dark:text-red-300"
            }`}
        >
            {AUTH_MESSAGES[authResult]}
        </div>
    );
}