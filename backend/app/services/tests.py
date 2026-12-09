import json
from typing import Any


def parse_test(content: str | None) -> dict[str, Any] | None:
    if not content:
        return None
    try:
        data = json.loads(content)
    except json.JSONDecodeError:
        return None
    if not isinstance(data, dict) or not isinstance(data.get("questions"), list):
        return None
    return data


def sanitize_test_content(content: str | None) -> str | None:
    data = parse_test(content)
    if data is None:
        return content
    safe_questions = []
    for question in data["questions"]:
        safe_questions.append(
            {
                "id": question["id"],
                "text": question["text"],
                "options": [
                    {"id": option["id"], "text": option["text"]}
                    for option in question.get("options", [])
                ],
            }
        )
    return json.dumps({"questions": safe_questions}, ensure_ascii=False)


def grade_test(content: str | None, answers: dict[str, str]) -> tuple[bool, int, int, dict[str, bool]]:
    data = parse_test(content)
    if data is None:
        raise ValueError("Некорректный формат теста")

    total = 0
    correct = 0
    details: dict[str, bool] = {}
    for question in data["questions"]:
        total += 1
        qid = str(question["id"])
        expected = str(question.get("correct_option_id", ""))
        given = str(answers.get(qid, ""))
        is_ok = bool(expected) and given == expected
        details[qid] = is_ok
        if is_ok:
            correct += 1

    passed = total > 0 and correct == total
    return passed, correct, total, details


def make_test(*questions: dict[str, Any]) -> str:
    return json.dumps({"questions": list(questions)}, ensure_ascii=False)


def q(qid: str, text: str, options: list[tuple[str, str]], correct: str) -> dict[str, Any]:
    return {
        "id": qid,
        "text": text,
        "options": [{"id": opt_id, "text": opt_text} for opt_id, opt_text in options],
        "correct_option_id": correct,
    }
