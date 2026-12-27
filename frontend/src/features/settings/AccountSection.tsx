import type { ReactNode, ElementType } from "react";
import { BiChevronRight, BiLogOut } from "react-icons/bi";

export function SettingsCard({
    id,
    title,
    description,
    children,
}: {
    id: string;
    title: string;
    description: string;
    children: ReactNode;
}) {
    return (
        <section
            id={id}
            className="min-w-0 scroll-mt-6 rounded-2xl border border-zinc-200 bg-white p-3 sm:p-5 dark:border-zinc-700 dark:bg-zinc-800"
        >
            <div className="mb-4">

                <h2 className="text-base font-bold text-zinc-900 dark:text-zinc-100">
                    {title}
                </h2>

                <p className="text-xs leading-relaxed text-zinc-500 dark:text-zinc-400">
                    {description}
                </p>

            </div>

            <div className="min-w-0 divide-y divide-zinc-100 dark:divide-zinc-700">
                {children}
            </div>

        </section>
    );
}

export function SettingsLinkRow({
    icon: Icon,
    title,
    description,
    value,
    onClick,
}: {
    icon: ElementType;
    title: string;
    description: string;
    value: string;
    onClick?: () => void;
}) {
    return (
        <button
            type="button"
            disabled={!onClick}
            onClick={onClick}
            className="flex min-h-11 w-full min-w-0 flex-col items-stretch gap-2 py-3 text-left transition-colors hover:opacity-75 sm:flex-row sm:items-center sm:justify-between sm:gap-3 disabled:cursor-default disabled:hover:opacity-100"
        >
            <div className="flex min-w-0 items-center gap-3">

                <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-zinc-100 text-zinc-600 dark:bg-zinc-700 dark:text-zinc-300">
                    <Icon size={18} />
                </div>

                <div className="min-w-0">

                    <p className="text-sm font-medium text-zinc-900 [overflow-wrap:anywhere] dark:text-zinc-100">
                        {title}
                    </p>

                    <p className="text-xs leading-relaxed text-zinc-500 [overflow-wrap:anywhere] dark:text-zinc-400">
                        {description}
                    </p>

                </div>
            </div>

            <span className="flex max-w-full items-center gap-1 self-end text-xs font-medium text-zinc-500 [overflow-wrap:anywhere] sm:max-w-[40%] sm:self-auto dark:text-zinc-400">

                {value}

                {onClick && (
                    <BiChevronRight
                        size={16}
                        className="shrink-0"
                    />
                )}

            </span>
        </button>
    );
}

export function SettingsToggleRow({
    icon: Icon,
    title,
    description,
    checked,
    onChange,
}: {
    icon: ElementType;
    title: string;
    description: string;
    checked: boolean;
    onChange: () => void;
}) {
    return (
        <div className="flex min-w-0 items-center justify-between gap-3 py-3">

            <div className="flex min-w-0 items-center gap-3">

                <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-zinc-100 text-zinc-600 dark:bg-zinc-700 dark:text-zinc-300">
                    <Icon size={18} />
                </div>

                <div className="min-w-0">

                    <p className="text-sm font-medium text-zinc-900 [overflow-wrap:anywhere] dark:text-zinc-100">
                        {title}
                    </p>

                    <p className="text-xs leading-relaxed text-zinc-500 [overflow-wrap:anywhere] dark:text-zinc-400">
                        {description}
                    </p>

                </div>
            </div>

            <button
                type="button"
                role="switch"
                aria-label={title}
                aria-checked={checked}
                onClick={onChange}
                className="flex min-h-11 min-w-11 shrink-0 items-center justify-center"
            >
                <span
                    className={`relative inline-flex h-6 w-11 rounded-full border-2 border-transparent transition-colors ${
                        checked
                            ? "bg-indigo-600"
                            : "bg-zinc-200 dark:bg-zinc-600"
                    }`}
                >
                    <span
                        className={`inline-block h-5 w-5 transform rounded-full bg-white shadow transition-transform ${
                            checked
                                ? "translate-x-5"
                                : "translate-x-0"
                        }`}
                    />
                </span>
            </button>

        </div>
    );
}

export function AccountSection({
    onLogout,
}: {
    onLogout: () => void;
}) {
    return (
        <SettingsCard
            id="section-account"
            title="アカウント"
            description="アカウントの管理"
        >
            <SettingsLinkRow
                icon={BiLogOut}
                title="ログアウト"
                description="このアカウントからログアウトします"
                value="ログアウト"
                onClick={onLogout}
            />
        </SettingsCard>
    );
}