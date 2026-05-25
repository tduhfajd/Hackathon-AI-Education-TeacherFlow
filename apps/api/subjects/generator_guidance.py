"""Method-family rules injected into the generator prompt."""

from __future__ import annotations

from apps.api.subjects.loader import get_subject

_FAMILY_RULES: dict[str, str] = {
    "math": (
        "Математика: сохраняй numeric_range_class и solution_uniqueness; формулы только в LaTeX "
        "($...$ / $$...$$). Не меняй тип задачи (дробь от числа ↔ уравнение — разные задачи)."
    ),
    "language_native": (
        "Родной язык / русский: не подменяй проверяемую орфограмму, пунктуационное правило или "
        "морфологическую цель задания. Меняй только контекст предложений, не целевое правило."
    ),
    "language_foreign": (
        "Иностранный язык (не demo-english): сохраняй целевую грамматику/лексику из subject_traits "
        "и invariants; не меняй CEFR-уровень. Для английского demo используй grammar_targets из профиля."
    ),
    "literature": (
        "Литература: не подменяй автора, произведение, эпоху и жанр, если они зафиксированы в "
        "инвариантах или условии. Меняй формулировку вопроса, не предмет анализа."
    ),
    "social_science": (
        "Обществознание / история / география / обществознание: не меняй эпоху, дату, личность, "
        "событие или страну, если они указаны в условии или инвариантах. Меняй только второстепенные "
        "детали сюжета или источник, сохраняя проверяемый факт."
    ),
    "natural_science": (
        "Естественные науки (физика, химия, биология): не меняй физический закон, величину, "
        "единицы измерения и тип эксперимента без явной стратегии units_names. Числа — в том же "
        "порядке величин, что в оригинале."
    ),
    "informatics": (
        "Информатика: сохраняй язык/нотацию (блок-схема, псевдокод, Python), структуру алгоритма "
        "и тип задачи (цикл, ветвление, массив). Не добавляй новые ветки логики."
    ),
    "arts": (
        "Искусство: не меняй художника, произведение, стиль и технику, если они заданы в условии. "
        "Меняй только второстепенные описания или примеры."
    ),
    "technology": (
        "Технология / труд: не добавляй опасные инструкции, острые инструменты, огонь, химикаты "
        "без защиты. Сохраняй тип изделия/процесса из условия."
    ),
    "physical_education": (
        "Физкультура: не добавляй травмоопасные упражнения, соревновательный риск или медицинские "
        "противопоказания. Сохраняй тип двигательной задачи (норматив, техника, схема)."
    ),
    "safety": (
        "ОБЖ / безопасность: не создавай сценарии реального риска, травм, пожара, оружия. "
        "Сохраняй правило/ситуацию из условия, меняй только нейтральные детали."
    ),
    "project": (
        "Проектная деятельность: сохраняй этап проекта, роль участника и критерий оценки. "
        "Не добавляй новые обязательные этапы."
    ),
    "generic": (
        "Общие предметы: сохраняй subject, steps, operations, bloom_level и инварианты. "
        "Меняй только параметры, явно разрешённые стратегиями вариации."
    ),
}

_GENERIC_SUBJECT_RULES = (
    "**Общие правила для всех предметов:**\n"
    "- Сохраняй `subject`, `method_family`, steps, operations, bloom_level, answer_form из профиля.\n"
    "- Уважай инварианты оригинала — они важнее стратегий вариации.\n"
    "- Для предметов вне math/english: math/english-поля в variant.profile = null, "
    "добавь `method_family` как в оригинале.\n"
    "- Не понижай и не повышай bloom_level без явной причины в repair_notes."
)


def resolve_method_family(*, subject: str, method_family: str | None) -> str:
    if method_family:
        return method_family
    entry = get_subject(subject)
    if entry is not None:
        return entry.method_family
    if subject in ("math", "english"):
        return "math" if subject == "math" else "language_foreign"
    return "generic"


def format_subject_family_rules(*, subject: str, method_family: str | None) -> str:
    """Human-readable family constraints for the generator prompt."""
    family = resolve_method_family(subject=subject, method_family=method_family)
    specific = _FAMILY_RULES.get(family, _FAMILY_RULES["generic"])
    return f"{_GENERIC_SUBJECT_RULES}\n\n**Правила для method_family={family}:**\n{specific}"
