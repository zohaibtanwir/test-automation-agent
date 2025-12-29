'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { Wand2, History, Settings } from 'lucide-react';
import { clsx } from 'clsx';

const navigation = [
  { name: 'Generator', href: '/automation', icon: Wand2 },
  { name: 'History', href: '/automation/history', icon: History },
  { name: 'Settings', href: '/settings/github-tokens', icon: Settings },
];

export function Header() {
  const pathname = usePathname();

  return (
    <header className="border-b bg-white">
      <div className="container mx-auto px-4">
        <div className="flex h-16 items-center justify-between">
          {/* Logo */}
          <Link href="/automation" className="flex items-center gap-2">
            <Wand2 className="h-6 w-6 text-red-600" />
            <span className="font-semibold text-lg">Test Automation Agent</span>
          </Link>

          {/* Navigation */}
          <nav className="flex items-center gap-6">
            {navigation.map((item) => {
              const Icon = item.icon;
              const isActive = pathname === item.href ||
                (item.href !== '/automation' && pathname.startsWith(item.href));

              return (
                <Link
                  key={item.name}
                  href={item.href}
                  className={clsx(
                    'text-sm font-medium flex items-center gap-1 transition-colors',
                    isActive
                      ? 'text-red-600'
                      : 'text-gray-600 hover:text-red-600'
                  )}
                >
                  <Icon className="h-4 w-4" />
                  {item.name}
                </Link>
              );
            })}
          </nav>
        </div>
      </div>
    </header>
  );
}
