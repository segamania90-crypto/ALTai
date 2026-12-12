from core.ai_explain import get_ai_explanation

if __name__ == "__main__":
    # Пример кода P0301: пропуски зажигания в cilindro 1
    code = "P0301"
    description = "Missfire detected cylinder 1"  # описание на английском, можно взять из БД
    lang = "ru"
    explanation = get_ai_explanation(code, description, lang)
    print(f"Код: {code}")
    print(f"Описание: {description}")
    print(f"Язык: {lang}")
    print("AI объяснение:")
    print(explanation)