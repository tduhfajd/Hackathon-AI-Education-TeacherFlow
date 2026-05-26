import Image from "next/image";
import Link from "next/link";

const LOGO_WIDTH = 1275;
const LOGO_HEIGHT = 248;

type SiteLogoProps = {
  /** When set, logo is clickable. Omit on auth screens. */
  href?: string;
  className?: string;
  priority?: boolean;
};

export function SiteLogo({ href, className, priority }: SiteLogoProps) {
  const img = (
    <Image
      src="/logo.png"
      alt="TeacherFlow"
      width={LOGO_WIDTH}
      height={LOGO_HEIGHT}
      priority={priority}
      className="h-8 w-auto sm:h-9"
    />
  );

  if (!href) {
    return <div className={className}>{img}</div>;
  }

  return (
    <Link
      href={href}
      className={className ?? "inline-flex shrink-0"}
      aria-label="TeacherFlow — на главную"
    >
      {img}
    </Link>
  );
}
