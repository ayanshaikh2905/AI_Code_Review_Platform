import { ScanSearch } from 'lucide-react';

export function Logo() {
  return (
    <div className="flex items-center gap-2.5">
      <div className="flex h-7 w-7 items-center justify-center rounded-md bg-foreground">
        <ScanSearch className="h-4 w-4 text-background" strokeWidth={2.25} aria-hidden />
      </div>
      <span className="text-sm font-semibold tracking-tight text-foreground">ReviewIQ</span>
    </div>
  );
}
