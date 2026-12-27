"use client";

import { useState } from "react";
import { BiShow, BiHide } from "react-icons/bi";

type PasswordInputProps = {
    id: string;
    label: string;
    value: string;
    onChange: (value: string) => void;
    placeholder: string;
    autoComplete: "current-password" | "new-password";
};

export default function PasswordInput({
    id,
    label,
    value,
    onChange,
    placeholder,
    autoComplete,
}: PasswordInputProps) {
    const [isVisible, setIsVisible] = useState(false);

    return (
        <div className="min-w-0 space-y-2">

            <label
                htmlFor={id}
                className="block text-sm font-medium"
            >
                {label}
            </label>

            <div className="relative">

                <input
                    id={id}
                    type={isVisible ? "text" : "password"}
                    value={value}
                    onChange={(e) => onChange(e.target.value)}
                    placeholder={placeholder}
                    autoComplete={autoComplete}
                    required
                    className="min-h-11 w-full rounded-lg border border-zinc-300 py-3 pl-3 pr-14 text-base outline-none focus:border-green-500 sm:pl-4 dark:border-zinc-600 dark:bg-zinc-900"
                />

                <button
                    type="button"
                    onClick={() => setIsVisible((prev) => !prev)}
                    aria-label={
                        isVisible
                            ? "パスワードを隠す"
                            : "パスワードを表示する"
                    }
                    className="absolute right-1 top-1/2 flex min-h-11 min-w-11 -translate-y-1/2 items-center justify-center rounded-lg text-zinc-500 transition-colors hover:text-green-600"
                >
                    {isVisible ? (
                        <BiHide size={22} />
                    ) : (
                        <BiShow size={22} />
                    )}
                </button>

            </div>
        </div>
    );
}