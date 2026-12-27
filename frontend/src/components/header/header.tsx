import AuthStatus from "@/features/auth/AuthStatus";

export function Header() {
    return (
        <header className="flex min-h-16 w-full shrink-0 items-center justify-between gap-3 border-b border-slate-800 bg-slate-900 px-3 py-2 text-white sm:px-6">

            <span className="shrink-0 text-lg font-bold sm:text-xl">
                Hobbix
            </span>

            <AuthStatus />
        </header>
    );
}