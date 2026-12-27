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
            if (
                event.key === "Escape" &&
                !isSaving
            ) {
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
            className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-3 backdrop-blur-sm sm:p-4"
        >

            <div
                role="dialog"
                aria-modal="true"
                aria-labelledby="theme-modal-title"
                onClick={(event) =>
                    event.stopPropagation()
                }
                className="max-h-[calc(100dvh-2rem)] w-full min-w-0 max-w-md overflow-y-auto overscroll-contain rounded-2xl border border-zinc-200 bg-white p-4 shadow-2xl sm:p-6 dark:border-zinc-700 dark:bg-zinc-900"
            >

                {/* モーダルヘッダー */}
                <div className="mb-4 flex items-center justify-between gap-3 border-b border-zinc-200 pb-3 dark:border-zinc-700">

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
                        className="flex min-h-11 min-w-11 shrink-0 items-center justify-center rounded-lg text-zinc-500 hover:bg-zinc-100 dark:hover:bg-zinc-800 disabled:opacity-50"
                    >
                        <BiX size={22} />
                    </button>

                </div>

                {/* テーマ選択 */}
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
                                className={`flex min-h-12 w-full min-w-0 items-center justify-between gap-3 rounded-xl border p-3 text-left text-sm transition-colors sm:p-4 disabled:opacity-50 ${
                                    isSelected
                                        ? "border-indigo-600 bg-indigo-50 font-semibold text-indigo-600 dark:bg-indigo-950 dark:text-indigo-300"
                                        : "border-zinc-200 hover:bg-zinc-50 dark:border-zinc-700 dark:hover:bg-zinc-800"
                                }`}
                            >

                                <span className="min-w-0 [overflow-wrap:anywhere]">
                                    {option.label}
                                </span>

                                {isSelected && (
                                    <BiCheck
                                        size={20}
                                        className="shrink-0"
                                    />
                                )}

                            </button>
                        );
                    })}

                </div>
            </div>
        </div>
    );
}