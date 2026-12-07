import type { ReactNode } from "react";

type AuthLayoutProps = {
    title: string;
    description: string;
    children: ReactNode;
};

export default function AuthLayout({
    title,
    description,
    children,
}: AuthLayoutProps) {
    return (
        <main className="flex min-h-dvh items-center justify-center bg-zinc-50 px-4 py-8 dark:bg-zinc-900">
            <div className="w-full max-w-md rounded-2xl border border-zinc-200 p-8 shadow-sm dark:border-zinc-700 dark:bg-zinc-800">
                <div className="mb-8 text-center">
                    <h1 className="text-3xl font-bold text-green-600">
                        HobbySNS
                    </h1>

                    <h2 className="mt-6 text-2xl font-bold">
                        {title}
                    </h2>

                    <p className="mt-2 text-sm text-zinc-500">
                        {description}
                    </p>
                </div>
                {children}
            </div>
        </main>
    );
}