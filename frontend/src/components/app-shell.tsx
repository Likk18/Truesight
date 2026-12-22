import React from 'react';
import { FileText, Activity, LayoutDashboard, Server, Plus } from 'lucide-react';

interface AppShellProps {
  currentTab: 'setup' | 'assessment' | 'reports' | 'analytics';
  onTabChange: (tab: 'setup' | 'assessment' | 'reports' | 'analytics') => void;
  onNewCase?: () => void;
  children: React.ReactNode;
}

const NAV_ITEMS: Array<{
  id: 'setup' | 'assessment' | 'reports' | 'analytics';
  label: string;
  icon: React.ComponentType<{ className?: string }>;
}> = [
  { id: 'setup', label: 'Case Setup', icon: LayoutDashboard },
  { id: 'assessment', label: 'Assessment', icon: Activity },
  { id: 'reports', label: 'Evidence & Reports', icon: FileText },
  { id: 'analytics', label: 'System & Analytics', icon: Server },
];

export const AppShell: React.FC<AppShellProps> = ({ currentTab, onTabChange, onNewCase, children }) => {
  const isAssessment = currentTab === 'assessment';

  return (
    <div
      className={`min-h-screen bg-background flex flex-col lg:flex-row text-foreground ${
        isAssessment ? 'lg:h-screen lg:overflow-hidden' : ''
      }`}
    >
      {/* Left Sidebar (desktop) / Compact Top Bar (mobile) */}
      <aside className="bg-card border-b lg:border-b-0 lg:border-r border-border lg:w-52 xl:w-[216px] shrink-0 flex flex-col lg:h-screen lg:sticky lg:top-0 z-40">
        <div className="px-4 py-4 lg:py-5 border-b border-border flex items-center justify-between lg:block">
          <div className="flex items-center gap-3 min-w-0">
            <div className="w-9 h-9 rounded-lg bg-foreground text-card flex items-center justify-center font-extrabold text-sm tracking-tight shrink-0 shadow-card">
              TS
            </div>
            <div className="truncate">
              <span className="text-base font-bold tracking-tight text-foreground block leading-tight">
                TruSight
              </span>
              <span className="text-[11px] text-muted-foreground block truncate">
                Assessment Workbench
              </span>
            </div>
          </div>
          <div className="lg:hidden flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-surface-muted/70 border border-border text-[11px] font-medium text-muted-foreground shrink-0">
            <span className="w-1.5 h-1.5 rounded-full bg-success" aria-hidden="true" />
            <span className="tabular-nums">:8000</span>
          </div>
        </div>

        {onNewCase && (
          <div className="px-2.5 pt-2.5 lg:px-3 lg:pt-3">
            <button
              type="button"
              onClick={onNewCase}
              className="w-full px-3 py-2 rounded-lg text-sm font-semibold bg-foreground text-card hover:bg-foreground/90 shadow-card flex items-center justify-center gap-2 transition-colors"
            >
              <Plus className="w-4 h-4 shrink-0" />
              <span>New Case</span>
            </button>
          </div>
        )}

        <nav
          aria-label="Primary Navigation"
          className="flex lg:flex-col gap-1 p-2.5 lg:p-3 overflow-x-auto lg:overflow-y-auto flex-1"
        >
          {NAV_ITEMS.map(({ id, label, icon: Icon }) => {
            const active = currentTab === id;
            return (
              <button
                key={id}
                type="button"
                onClick={() => onTabChange(id)}
                aria-current={active ? 'page' : undefined}
                className={`px-3 py-2.5 rounded-lg text-sm font-semibold transition-colors flex items-center gap-2.5 whitespace-nowrap lg:w-full text-left ${
                  active
                    ? 'bg-primary text-primary-foreground shadow-card'
                    : 'text-muted-foreground hover:bg-surface-muted hover:text-foreground'
                }`}
              >
                <Icon className="w-4 h-4 shrink-0" />
                <span>{label}</span>
              </button>
            );
          })}
        </nav>

        <div className="hidden lg:flex flex-col gap-2 px-4 py-3.5 border-t border-border bg-background/40">
          <div className="flex items-center gap-2 text-xs font-medium text-foreground">
            <span className="w-2 h-2 rounded-full bg-success" aria-hidden="true" />
            <span className="tabular-nums">Localhost :8000</span>
          </div>
          <p className="text-[11px] text-muted-foreground leading-snug">
            Cautionary Indicators Only
          </p>
        </div>
      </aside>

      {/* Main Content Area */}
      <main
        className={`flex-1 min-w-0 w-full ${
          isAssessment
            ? 'p-3 lg:h-screen lg:overflow-hidden flex flex-col'
            : 'px-4 sm:px-6 lg:px-8 py-6 lg:py-8 max-w-[1600px] mx-auto'
        }`}
      >
        {children}
      </main>
    </div>
  );
};
