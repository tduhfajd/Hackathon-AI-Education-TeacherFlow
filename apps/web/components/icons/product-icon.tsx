import { cn } from "@/lib/utils";
import { PRODUCT_ICONS, type ProductIconName } from "@/lib/product-icons";

const SIZE_CLASS = {
  xs: "h-3.5 w-3.5",
  sm: "h-4 w-4",
  md: "h-5 w-5",
  lg: "h-6 w-6",
} as const;

type ProductIconProps = {
  name: ProductIconName;
  size?: keyof typeof SIZE_CLASS;
  className?: string;
  title?: string;
};

export function ProductIcon({
  name,
  size = "sm",
  className,
  title,
}: ProductIconProps) {
  const Icon = PRODUCT_ICONS[name];
  return (
    <Icon
      className={cn(SIZE_CLASS[size], "shrink-0", className)}
      strokeWidth={2}
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden={title ? undefined : true}
      aria-label={title}
    />
  );
}
