import {
  ClipboardListIcon,
  FileCheckIcon,
  FileTextIcon,
  LayoutDashboardIcon,
  ScrollTextIcon,
  SearchCheckIcon,
  SettingsIcon,
  type LucideIcon,
} from "lucide-react";

export interface NavItem {
  href: string;
  label: string;
  icon: LucideIcon;
}

export interface NavGroup {
  label: string;
  items: NavItem[];
}

export const NAV: NavGroup[] = [
  {
    label: "Verify",
    items: [
      { href: "/", label: "Overview", icon: LayoutDashboardIcon },
      { href: "/documents", label: "Documents", icon: FileTextIcon },
      { href: "/checker", label: "Citation checker", icon: SearchCheckIcon },
      { href: "/runs", label: "Verification runs", icon: FileCheckIcon },
    ],
  },
  {
    label: "Organization",
    items: [
      { href: "/reports", label: "Reports", icon: ClipboardListIcon },
      { href: "/audit", label: "Audit log", icon: ScrollTextIcon },
      { href: "/settings", label: "Settings", icon: SettingsIcon },
    ],
  },
];

export const NAV_ITEMS: NavItem[] = NAV.flatMap((g) => g.items);

/** The nav item a path belongs to: exact match for "/", prefix match otherwise. */
export function activeNavItem(pathname: string): NavItem | undefined {
  const path = pathname.replace(/\/+$/, "") || "/";
  if (path === "/") return NAV_ITEMS.find((i) => i.href === "/");
  return NAV_ITEMS.filter((i) => i.href !== "/" && (path === i.href || path.startsWith(`${i.href}/`))).sort(
    (a, b) => b.href.length - a.href.length,
  )[0];
}

export function isActive(item: NavItem, pathname: string): boolean {
  return activeNavItem(pathname)?.href === item.href;
}
