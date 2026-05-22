# Иконки TeacherFlow

Outline-иконки **Lucide** (stroke 2, скруглённые концы) — в том же стиле, что пиктограмма в логотипе (документ + галочка).

## Использование

| Где | Как |
|-----|-----|
| React UI | `<ProductIcon name="upload" />` из `@/components/icons/product-icon` |
| Презентация / Figma | Перетащить SVG из этой папки или вставить по URL `/icons/upload.svg` |
| Цвет акцента | `#2563EB` / `#3B82F6` (как синий в `logo.png`) |

## Соответствие слайдам и продукту

| Файл | Смысл |
|------|--------|
| `users.svg` | Класс, контрольная (слайд 4) |
| `languages.svg` | Английский |
| `user-round.svg` | Репетитор / ученик |
| `refresh-cw.svg` | Пересдача, перегенерация |
| `upload.svg` | Загрузка файла / фото |
| `file-text.svg` | Текстовый эталон |
| `sparkles.svg` | Генерация ИИ |
| `shield-check.svg` | Structural judge |
| `scale.svg` | Difficulty judge |
| `scan-search.svg` | Semantic judge |
| `hash.svg` | Вариация «числа» |
| `book-open.svg` | Вариация «контекст» |
| `replace.svg` | Вариация «синонимы» |
| `download.svg` | Экспорт PDF/DOCX/ZIP |
| `share-2.svg` | Публичная ссылка |
| `library.svg` | Библиотека заданий |
| `layout-grid.svg` | Карточки вариантов |
| `git-compare.svg` | Diff эталон ↔ вариант |
| `circle-check.svg` | Успех / шаг готов |
| `sigma.svg` | Предмет «математика» |
| `calculator.svg` | Запасной символ для математики |

## Обновление набора

Иконки копируются из `lucide-static` (devDependency):

```bash
cd apps/web
npm run icons:sync
```
