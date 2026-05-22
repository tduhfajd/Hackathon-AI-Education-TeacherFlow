# TeacherFlow Design System

> Источник правды для UI. Сгенерировано по протоколу [open-design/skills/design-brief](file:///Users/vadimevgrafov/open-design/skills/design-brief/SKILL.md)  
> с учётом [craft/anti-ai-slop](file:///Users/vadimevgrafov/open-design/craft/anti-ai-slop.md) и [craft/typography](file:///Users/vadimevgrafov/open-design/craft/typography.md).

## Visual Theme & Atmosphere

- **Mood:** professional_minimal — спокойный рабочий инструмент для учителя, не маркетинговый лендинг.
- **Feel:** уверенный, читаемый, без «AI slop» (градиенты в hero, фиолетовый indigo, emoji-иконки).
- **Аудитория:** учитель 5–9 / A2–B1, проверяет варианты перед уроком; жюри на скринкасте должно за 5 секунд увидеть методологию и вердикт.
- **References:** Linear, Notion (светлая панель), школьные рабочие тетради — ясная типографика, мало декора.

## Color Palette & Roles

| Token | Hex | HSL (для CSS vars) | Роль |
|-------|-----|-------------------|------|
| Canvas | `#F8FAFC` | `210 40% 98%` | Фон страницы |
| Surface | `#FFFFFF` | `0 0% 100%` | Карточки, панели |
| Text primary | `#0F172A` | `222 47% 11%` | Заголовки, основной текст |
| Text secondary | `#64748B` | `215 16% 47%` | Подписи, мета |
| Border | `#E2E8F0` | `214 32% 91%` | Рамки, разделители |
| **Brand accent** | `#3D52D5` | `231 53% 53%` | Primary CTA, ссылки, focus ring (≤3 на экран) |
| Accent hover | `#3347C4` | `231 53% 45%` | Hover primary |
| Verdict pass | `#15803D` | `160 84% 28%` | Успех, «готово к раздаче» |
| Verdict pass bg | `#ECFDF5` | `152 76% 94%` | Фон success-баннеров |
| Verdict warn | `#B45309` | `32 95% 38%` | Внимание, warn |
| Verdict warn bg | `#FFFBEB` | `48 96% 93%` | Фон attention-карточек |
| Verdict error | `#DC2626` | `0 72% 46%` | Repair / needs_review |
| Diff added | — | green 10% alpha | Подсветка в diff |
| Diff removed | — | red 8% alpha | Подсветка в diff |

**Запрещено:** `#6366f1`, `#4f46e5`, hero-градиенты purple→blue, цветная левая полоска на карточках.

## Typography Rules

- **Шрифт:** Inter (латиница + кириллица), одна гарнитура для display и body.
- **Display / H1:** 700, `text-3xl` / `tracking-tight` (`-0.02em` на крупных заголовках).
- **H2 / H3:** 600–700, `text-lg`–`text-xl`.
- **Body:** 400, `text-sm` / `text-base`, `leading-relaxed` (1.6).
- **Caption / UI labels:** 500, `text-xs`, `tracking-wide` (0.02em) для подписей; ALL CAPS только в trust-strip метках — с `tracking-wider` (0.06em+).
- **Mono:** system-ui monospace для policy version в trust strip при необходимости.

## Component Stylings

- **Buttons:** `rounded-md`, primary = brand accent fill; outline = border only; ghost для навигации.
- **Cards:** white surface, `1px` border, `rounded-lg`, **без** тяжёлой тени (flat или `shadow-sm` только на hover списка).
- **Inputs:** border `input`, focus `ring-2 ring-[accent]`, фон white.
- **Badges:** pill, verdict tones из CSS vars (`--verdict-*`).
- **Status banners:** verdict-header — цельные фоны pass/warn, иконки SVG (не emoji).

## Layout Principles

- **Max width:** `max-w-4xl` (dashboard), `max-w-5xl` (task detail).
- **Grid:** одна колонка контента; варианты — `md:grid-cols-2` на карточках.
- **Section spacing:** `space-y-6` / `space-y-10` между крупными блоками.
- **Padding:** `px-6 py-10` на страницах, `p-4`–`p-6` в карточках.
- **App shell:** общий `bg-background`, header с logo + title + actions.

## Depth & Elevation

- **Shadows:** minimal — список заданий hover `bg-muted/40`, карточки без `shadow-lg`.
- **Borders:** основной разделитель `border-border`; attention variant `border-2` verdict-warn border.

## Do's and Don'ts

- DO использовать только токены из этой палитры в `globals.css` / Tailwind semantic colors.
- DO держать brand accent на primary-кнопках, одной ссылке-акценте и focus — не больше ~3 заметных пятен на viewport.
- DO писать подписи на русском, plain language для вердиктов (см. `teacher_reasons.py`, `verdict-reasons.ts`).
- DO показывать trust strip: «эталонный набор: 15 задач (CI)».
- DON'T invent hex в компонентах — только `hsl(var(--…))` или semantic Tailwind.
- DON'T использовать emoji в статус-баннерах (заменить на `ProductIcon`).
- DON'T градиенты, parallax, stock hero imagery.
- DON'T технические строки `profile: symmetric_delta` в UI.

## Responsive Behavior

- Breakpoints: Tailwind `sm` 640, `md` 768, `lg` 1024.
- Mobile: одна колонка, header stack, карточки вариантов full width.
- Tablet+: две колонки вариантов, header row.
- Touch targets ≥ 44px на кнопках (`h-10` default).

## Agent Prompt Guide

- Реализация: Next.js 14 + Tailwind + shadcn-подобные primitives в `apps/web/components/ui/`.
- `primary` в Tailwind = brand accent (`--accent-600`), не default slate.
- Новые страницы оборачивать в `AppPage` из `components/layout/app-page.tsx`.
- Diff viewer: русский `codeFoldMessageRenderer`, подсказка над блоком сравнения.
- При изменении цветов — bump не нужен для goldset; при смене copy вердиктов — только UI.
