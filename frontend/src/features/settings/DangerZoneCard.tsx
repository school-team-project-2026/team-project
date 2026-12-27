import { BiError } from "react-icons/bi";

export function DangerZoneCard() {
    return (
        <section className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-red-200 bg-red-50 p-5 dark:border-red-900 dark:bg-red-950">
            <div className="flex items-center gap-3">
                <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-red-100 text-red-600 dark:bg-red-900 dark:text-red-300">
                    <BiError size={20} />
                </div>

                <div>
                    <h2 className="text-sm font-bold text-red-600 dark:text-red-300">
                        アカウント削除
                    </h2>

                    <p className="mt-1 text-xs text-red-500 dark:text-red-400">
                        この機能は現在準備中です。
                    </p>
                </div>
            </div>

            <button
                type="button"
                disabled
                className="cursor-not-allowed rounded-xl border border-red-200 px-4 py-2 text-xs font-semibold text-red-600 opacity-50 dark:border-red-900 dark:text-red-300"
            >
                利用できません
            </button>
        </section>
    );
}