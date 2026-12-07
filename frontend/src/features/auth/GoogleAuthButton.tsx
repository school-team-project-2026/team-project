"use client";

import { FcGoogle } from "react-icons/fc";

type GoogleAuthButtonProps = {
    mode: "login" | "register";
};

export default function GoogleAuthButton({
    mode,
}: GoogleAuthButtonProps) {
    const handleGoogleAuth = () => {
        //認証APIの連携
    };

    return (
        <div className="space-y-4">
            <div className="flex items-center gap-4">
                <div className="h-px flex-1 bg-zinc-300 dark:bg-zinc-600" />

                <span className="text-sm text-zinc-500">
                    または
                </span>

                <div className="h-px flex-1 bg-zinc-300 dark:bg-zinc-600" />
            </div>

            <button
                type="button"
                onClick={handleGoogleAuth}
                className="flex w-full items-center justify-center gap-3 rounded-lg border border-zinc-300 bg-white py-3 text-sm font-medium text-zinc-700 transition-colors hover:bg-zinc-100 dark:border-zinc-600 dark:bg-zinc-800 dark:text-zinc-200 dark:hover:bg-zinc-700"
            >
                <FcGoogle size={22} />

                {mode === "login"
                    ?"Googleでログイン"
                    : "Googleで新規登録"
                }
            </button>
        </div>
    )
}