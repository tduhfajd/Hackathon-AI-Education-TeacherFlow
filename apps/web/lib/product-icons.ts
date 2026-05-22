import {
  ArrowLeft,
  BookOpen,
  Calculator,
  CircleCheckBig,
  ClipboardList,
  Download,
  FileText,
  GitCompare,
  GraduationCap,
  Hash,
  Languages,
  LayoutGrid,
  LibraryBig,
  LoaderCircle,
  Plus,
  RefreshCw,
  Replace,
  Scale,
  ScanSearch,
  Share2,
  ShieldCheck,
  Sigma,
  Sparkles,
  Upload,
  UserRound,
  Users,
  type LucideIcon,
} from "lucide-react";

/** Curated Lucide icons aligned with logo (outline, stroke 2). */
export const PRODUCT_ICONS = {
  "arrow-left": ArrowLeft,
  upload: Upload,
  "file-text": FileText,
  "circle-check": CircleCheckBig,
  sparkles: Sparkles,
  users: Users,
  languages: Languages,
  "user-round": UserRound,
  "refresh-cw": RefreshCw,
  download: Download,
  "share-2": Share2,
  library: LibraryBig,
  "layout-grid": LayoutGrid,
  "git-compare": GitCompare,
  scale: Scale,
  "shield-check": ShieldCheck,
  "scan-search": ScanSearch,
  hash: Hash,
  "book-open": BookOpen,
  replace: Replace,
  plus: Plus,
  loader: LoaderCircle,
  "clipboard-list": ClipboardList,
  sigma: Sigma,
  calculator: Calculator,
  "graduation-cap": GraduationCap,
} as const satisfies Record<string, LucideIcon>;

export type ProductIconName = keyof typeof PRODUCT_ICONS;

/** Static SVG twins live in `public/icons/{name}.svg` (for slides / Figma). */
export function productIconSvgPath(name: ProductIconName): string {
  return `/icons/${name}.svg`;
}
