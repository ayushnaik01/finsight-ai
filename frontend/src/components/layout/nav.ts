import {
  Clock,
  FileText,
  GitCompareArrows,
  LayoutDashboard,
  MessagesSquare,
  Scale,
  Sparkles,
  Star,
  type LucideIcon,
} from "lucide-react";

export interface NavItem {
  label: string;
  href: string;
  icon: LucideIcon;
}

export interface NavGroup {
  title: string;
  items: NavItem[];
}

export const NAV_GROUPS: NavGroup[] = [
  {
    title: "Research",
    items: [
      { label: "Overview", href: "/overview", icon: LayoutDashboard },
      { label: "Research", href: "/research", icon: Sparkles },
      { label: "Documents", href: "/documents", icon: FileText },
      { label: "Chat", href: "/chat", icon: MessagesSquare },
      { label: "Compare", href: "/compare", icon: Scale },
      { label: "Research Diff", href: "/diff", icon: GitCompareArrows },
    ],
  },
  {
    title: "Library",
    items: [
      { label: "Watchlist", href: "/watchlist", icon: Star },
      { label: "History", href: "/history", icon: Clock },
    ],
  },
];
