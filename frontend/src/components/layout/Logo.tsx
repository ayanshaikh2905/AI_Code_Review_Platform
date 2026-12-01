import { ScanSearch } from 'lucide-react';

export function Logo() {
  return (
    <div className="flex items-center gap-2.5">
      <div className="logo-sheen flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-br from-indigo-500 to-violet-600 shadow-md shadow-indigo-500/30">
        <ScanSearch className="h-4 w-4 text-white" aria-hidden />
      </div>
      <span className="text-sm font-semibold tracking-tight text-foreground">ReviewIQ</span>
    </div>
  );
}
