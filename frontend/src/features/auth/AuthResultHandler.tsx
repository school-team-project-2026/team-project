"use client";

import { AUTH_MESSAGES, isAuthResult } from "./authMessages";
import { useSearchParams} from "next/navigation";

export default function AuthResultHandler() {
    const searchParams = useSearchParams();
    const authResult = searchParams.get("auth");

    if (!authResult || !isAuthResult(authResult)) {
        return null;
    }

    const isSuccess = authResult === "success";

    return (
        <div
            role={isSuccess ? "status" : "alert"}
            className={`rounded-lg border p-4 text-sm ${
                isSuccess
                    ?"border-green-200 bg-green-50 text-green-700 dark:border-green-900 dark:bg-green-950 dark:text-green-300"
                    :"border-red-200 bg-red-50 text-red-700 dark:border-red-900 dark:bg-red-950 dark:text-red-300"
            }`}
        >
            {AUTH_MESSAGES[authResult]}
        </div>
    )
}