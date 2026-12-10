import React from 'react';
import AuthStatus from '@/features/auth/AuthStatus';

export const Header: React.FC = () => {
    return (
        <header className="flex h-16 w-full shrink-0 items-center justify-between border-b border-slate-800 bg-slate-900 px-6 text-white">
            <span className="text-lg font-bold">Header</span>

            <AuthStatus/>
        </header>
    )
}