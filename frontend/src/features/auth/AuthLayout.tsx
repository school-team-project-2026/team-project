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
        <main className="flex min-h-dvh flex-col items-center bg-zinc-50 px-3 py-4 sm:px-4 sm:py-8 dark:bg-zinc-900">

            <div className="my-auto w-full min-w-0 max-w-md rounded-2xl border border-zinc-200 bg-white p-4 shadow-sm sm:p-8 dark:border-zinc-700 dark:bg-zinc-800">

                <div className="mb-6 text-center sm:mb-8">

                    <h1 className="text-2xl font-bold text-green-600 sm:text-3xl">
                        HobbySNS
                    </h1>

                    <h2 className="mt-4 text-xl font-bold sm:mt-6 sm:text-2xl">
                        {title}
                    </h2>

                    <p className="mt-2 text-sm leading-relaxed text-zinc-500">
                        {description}
                    </p>

                </div>

                {children}

            </div>
        </main>
    );
}