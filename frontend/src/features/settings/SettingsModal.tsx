"use client";

import { useEffect } from "react";
import { BiX, BiCheck } from "react-icons/bi";

import type {
    UserSettings,
    EditModalType,
    ThemeOption,
} from "./UserSettings";

interface SettingsModalProps {
    modalType: EditModalType;
    settings: UserSettings;
    isSaving: boolean;
    onUpdate: (nextSettings: UserSettings) => Promise<void>;
    onClose: () => void;
}

const THEME_OPTIONS: {
    value: ThemeOption;
    label: string;
}[] = [
    {
        value: "system",
        label: "システム（端末に合わせる）",
    },
    {
        value: "light",
        label: "ライト",
    },
    {
        value: "dark",
        label: "ダーク",
    },
];

export function SettingsModal({
    modalType,
    settings,
    isSaving,
    onUpdate,
    onClose,
}: SettingsModalProps) {
    useEffect(() => {
        if (modalType !== "theme") return;

        const handleKeyDown = (event: KeyboardEvent) => {
            if (event.key === "Escape" && !isSaving) {
                onClose();
            }
        };

        window.addEventListener(
            "keydown",
            handleKeyDown
        );

        return () => {
            window.removeEventListener(
                "keydown",
                handleKeyDown
            );
        };
    }, [modalType, isSaving, onClose]);

    if (modalType !== "theme") return null;

    const handleSelect = async (theme: ThemeOption) => {
        if (isSaving) return;

        await onUpdate(
            settings.updateTheme(theme)
        );

        onClose();
    };

    return (
        <div
            onClick={() => {
                if (!isSaving) onClose();
            }}
            className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4 backdrop-blur-sm"
        >
            <div
                role="dialog"
                aria-modal="true"
                aria-labelledby="theme-modal-title"
                onClick={(event) => event.stopPropagation()}
                className="w-full max-w-md rounded-2xl border border-zinc-200 bg-white p-6 shadow-2xl dark:border-zinc-700 dark:bg-zinc-900"
            >
                <div className="mb-4 flex items-center justify-between border-b border-zinc-200 pb-3 dark:border-zinc-700">
                    <h3
                        id="theme-modal-title"
                        className="font-bold text-zinc-900 dark:text-zinc-100"
                    >
                        テーマの選択
                    </h3>

                    <button
                        type="button"
                        onClick={onClose}
                        disabled={isSaving}
                        aria-label="閉じる"
                        className="rounded-lg p-1 text-zinc-500 hover:bg-zinc-100 dark:hover:bg-zinc-800"
                    >
                        <BiX size={22} />
                    </button>
                </div>

                <div className="space-y-2">
                    {THEME_OPTIONS.map((option) => {
                        const isSelected =
                            settings.data.display.theme ===
                            option.value;

                        return (
                            <button
                                key={option.value}
                                type="button"
                                disabled={isSaving}
                                aria-pressed={isSelected}
                                onClick={() =>
                                    void handleSelect(option.value)
                                }
                                className={`flex w-full items-center justify-between rounded-xl border p-4 text-sm transition-colors disabled:opacity-50 ${
                                    isSelected
                                        ? "border-indigo-600 bg-indigo-50 font-semibold text-indigo-600 dark:bg-indigo-950 dark:text-indigo-300"
                                        : "border-zinc-200 hover:bg-zinc-50 dark:border-zinc-700 dark:hover:bg-zinc-800"
                                }`}
                            >
                                {option.label}

                                {isSelected && (
                                    <BiCheck size={20} />
                                )}
                            </button>
                        );
                    })}
                </div>
            </div>
        </div>
    );
}