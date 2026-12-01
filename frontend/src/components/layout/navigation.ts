import { FlaskConical, FolderGit2, GitPullRequest, LayoutDashboard, Settings, type LucideIcon } from 'lucide-react';

export interface NavItem {
  label: string;
  path: string;
  icon: LucideIcon;
}

export const NAV_ITEMS: NavItem[] = [
  { label: 'Overview', path: '/', icon: LayoutDashboard },
  { label: 'Repositories', path: '/repositories', icon: FolderGit2 },
  { label: 'Pull requests', path: '/pull-requests', icon: GitPullRequest },
  { label: 'Generators', path: '/generators', icon: FlaskConical },
  { label: 'Settings', path: '/settings', icon: Settings },
];

export function titleForPath(pathname: string): string {
  if (pathname.startsWith('/review/')) return 'Review';
  const match = NAV_ITEMS.filter((i) => i.path !== '/').find((i) => pathname.startsWith(i.path));
  return match?.label ?? 'Overview';
}
