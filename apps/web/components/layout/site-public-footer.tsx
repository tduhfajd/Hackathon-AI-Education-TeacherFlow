import Link from "next/link";

type SitePublicFooterProps = {
  /** On /zakazchik itself — hide self-link */
  showCustomerLink?: boolean;
};

/** Minimal footer for public pages; customer KB link is intentionally subtle. */
export function SitePublicFooter({ showCustomerLink = true }: SitePublicFooterProps) {
  return (
    <footer className="border-t border-border py-6">
      <div className="container mx-auto flex flex-wrap items-center justify-center gap-x-4 gap-y-2 px-6 text-center text-xs text-muted-foreground">
        <span>TeacherFlow · хакатон «ИИ для образования»</span>
        {showCustomerLink ? (
          <Link
            href="/zakazchik"
            className="text-muted-foreground/70 underline-offset-4 hover:text-muted-foreground hover:underline"
          >
            Страница заказчика
          </Link>
        ) : null}
      </div>
    </footer>
  );
}
