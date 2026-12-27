"use client";

import type { ReactNode } from "react";

import Link from "next/link";
import { usePathname } from "next/navigation";

import {
    BiHome,
    BiGlobe,
    BiSearchAlt2,
    BiWorld,
    BiSolidCog,
} from "react-icons/bi";

export interface SidebarItem {
    id: string;
    label: string;
    icon: ReactNode;
    href: string;
    badge?: string | number;
}

const SIDEBAR_ITEMS: SidebarItem[] = [
    {
        id: "home",
        label: "ホーム",
        href: "/",
        icon: <BiHome />,
    },
    {
        id: "abstraction",
        label: "抽象化",
        href: "/abstraction",
        icon: <BiGlobe />,
    },
    {
        id: "search",
        label: "検索",
        href: "/search",
        icon: <BiSearchAlt2 />,
    },
    {
        id: "sns",
        label: "SNS",
        href: "/sns",
        icon: <BiWorld />,
    },
    {
        id: "setting",
        label: "設定",
        href: "/setting",
        icon: <BiSolidCog />,
    },
];

// 現在のページを判定
function isActivePath(
    currentPath: string,
    href: string
): boolean {
    return (
        currentPath === href ||
        (
            href !== "/" &&
            currentPath.startsWith(`${href}/`)
        )
    );
}

// PC・タブレット用サイドバー
export function Sidebar() {
    const currentPath = usePathname() || "/";

    return (
        <aside className="hidden min-h-0 w-20 shrink-0 flex-col overflow-hidden border-r border-slate-800 bg-slate-900 text-slate-300 md:flex lg:w-64">

            <nav
                aria-label="メインナビゲーション"
                className="flex-1 overflow-y-auto py-4"
            >
                <ul className="space-y-1 px-2">
                    {SIDEBAR_ITEMS.map((item) => {
                        const isActive = isActivePath(
                            currentPath,
                            item.href
                        );

                        return (
                            <li key={item.id}>
                                <Link
                                    href={item.href}
                                    aria-current={
                                        isActive ? "page" : undefined
                                    }
                                    className={`relative flex min-h-14 flex-col items-center justify-center gap-1 rounded-lg px-2 py-3 font-medium transition-colors lg:flex-row lg:justify-start lg:gap-3 lg:px-3 ${
                                        isActive
                                            ? "bg-blue-600/10 text-blue-400"
                                            : "text-slate-400 hover:bg-slate-800 hover:text-slate-200"
                                    }`}
                                >
                                    {isActive && (
                                        <span className="absolute left-0 top-1/2 h-8 w-1 -translate-y-1/2 rounded-r-full bg-blue-500" />
                                    )}

                                    <span className="shrink-0 text-2xl lg:text-xl">
                                        {item.icon}
                                    </span>

                                    <span className="text-[10px] lg:text-sm">
                                        {item.label}
                                    </span>

                                    {item.badge !== undefined && (
                                        <span className="ml-auto hidden rounded-full bg-slate-800 px-2 py-0.5 text-xs lg:inline-block">
                                            {item.badge}
                                        </span>
                                    )}
                                </Link>
                            </li>
                        );
                    })}
                </ul>
            </nav>
        </aside>
    );
}

// スマートフォン用下部ナビゲーション
export function MobileNav() {
    const currentPath = usePathname() || "/";

    return (
        <nav
            aria-label="モバイルナビゲーション"
            className="w-full shrink-0 border-t border-slate-800 bg-slate-900 pb-[env(safe-area-inset-bottom)] text-slate-300 md:hidden"
        >
            <ul className="grid grid-cols-5">
                {SIDEBAR_ITEMS.map((item) => {
                    const isActive = isActivePath(
                        currentPath,
                        item.href
                    );

                    return (
                        <li key={item.id} className="min-w-0">
                            <Link
                                href={item.href}
                                aria-current={
                                    isActive ? "page" : undefined
                                }
                                className={`relative flex min-h-16 flex-col items-center justify-center gap-1 px-1 py-2 transition-colors ${
                                    isActive
                                        ? "bg-blue-600/10 text-blue-400"
                                        : "text-slate-400 hover:bg-slate-800 hover:text-slate-200"
                                }`}
                            >
                                {isActive && (
                                    <span className="absolute top-0 h-0.5 w-8 rounded-full bg-blue-500" />
                                )}

                                <span className="text-2xl">
                                    {item.icon}
                                </span>

                                <span className="text-[10px] font-medium">
                                    {item.label}
                                </span>
                            </Link>
                        </li>
                    );
                })}
            </ul>
        </nav>
    );
}