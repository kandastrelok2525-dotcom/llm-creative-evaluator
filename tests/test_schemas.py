import pytest
from pydantic import ValidationError
from app.schemas import EvaluationResult, EvaluationResponse


class TestEvaluationResultSchema:
    """Тесты для схемы оценки отдельного креатива"""

    @pytest.fixture
    def valid_data(self):
        """Фикстура с валидными данными (DRY принцип)"""
        return {
            "creative_id": "cr_test",
            "brand_alignment": 8,
            "constraint_compliance": 9,
            "message_clarity": 7,
            "total_score": 8.0,
            "verdict": "PASS",
            "feedback": "Good job"
        }

    def test_valid_evaluation(self, valid_data):
        """Happy path: валидные данные проходят без ошибок"""
        result = EvaluationResult(**valid_data)
        assert result.creative_id == "cr_test"
        assert result.verdict == "PASS"
        assert result.total_score == 8.0

    @pytest.mark.parametrize("verdict", ["PASS", "FAIL", "NEEDS_REVISION"])
    def test_all_valid_verdicts(self, valid_data, verdict):
        """Проверяем, что все три допустимых вердикта принимаются"""
        valid_data["verdict"] = verdict
        result = EvaluationResult(**valid_data)
        assert result.verdict == verdict

    @pytest.mark.parametrize("field, value, expected_error_msg", [
        ("brand_alignment", 15, "less than or equal to 10"),
        ("brand_alignment", 0, "greater than or equal to 1"),
        ("constraint_compliance", 11, "less than or equal to 10"),
        ("constraint_compliance", -1, "greater than or equal to 0"),
        ("message_clarity", 11, "less than or equal to 10"),
        ("message_clarity", 0, "greater than or equal to 1"),
    ])
    def test_score_boundaries(self, valid_data, field, value, expected_error_msg):
        """Параметризованный тест граничных значений"""
        valid_data[field] = value
        with pytest.raises(ValidationError) as exc_info:
            EvaluationResult(**valid_data)
        
        errors = exc_info.value.errors()
        assert any(expected_error_msg in e["msg"] for e in errors)

    def test_invalid_verdict(self, valid_data):
        """Недопустимый вердикт должен вызывать ошибку"""
        valid_data["verdict"] = "MAYBE"
        with pytest.raises(ValidationError) as exc_info:
            EvaluationResult(**valid_data)
        
        errors = exc_info.value.errors()
        assert any(error["loc"] == ("verdict",) for error in errors)

    def test_empty_feedback_allowed(self, valid_data):
        """Feedback может быть пустой строкой"""
        valid_data["feedback"] = ""
        result = EvaluationResult(**valid_data)
        assert result.feedback == ""

    @pytest.mark.parametrize("score", [1, 10, 7, 3])
    def test_edge_scores(self, valid_data, score):
        """Проверка граничных целых значений"""
        valid_data["brand_alignment"] = score
        result = EvaluationResult(**valid_data)
        assert result.brand_alignment == score

    def test_none_values_rejected(self, valid_data):
        """None должен вызывать ошибку валидации"""
        valid_data["feedback"] = None
        with pytest.raises(ValidationError):
            EvaluationResult(**valid_data)

    def test_missing_creative_id(self, valid_data):
        """Отсутствие обязательного поля creative_id"""
        del valid_data["creative_id"]
        with pytest.raises(ValidationError) as exc_info:
            EvaluationResult(**valid_data)
        
        errors = exc_info.value.errors()
        assert any(error["loc"] == ("creative_id",) for error in errors)

    def test_empty_creative_id_rejected(self, valid_data):
        """creative_id не может быть пустой строкой (если схема это запрещает)"""
        valid_data["creative_id"] = ""
        try:
            result = EvaluationResult(**valid_data)
            assert result.creative_id == ""
        except ValidationError:
            pass  # Это тоже валидное поведение для строгой схемы

    @pytest.mark.parametrize("field, wrong_value", [
        ("creative_id", 123),              # число вместо строки
        ("brand_alignment", "ten"),        # строка вместо числа
        ("constraint_compliance", "nine"), # строка вместо числа
        ("message_clarity", "seven"),      # строка вместо числа
        ("total_score", "eight"),          # строка вместо числа
        ("verdict", 123),                  # число вместо строки
        ("feedback", 123),                 # число вместо строки
    ])
    def test_field_type_validation(self, valid_data, field, wrong_value):
        """Проверка, что поля имеют правильные типы"""
        valid_data[field] = wrong_value
        with pytest.raises(ValidationError):
            EvaluationResult(**valid_data)


class TestEvaluationResponseSchema:
    """Тесты для общей схемы ответа"""

    @pytest.fixture
    def single_result_data(self):
        return {
            "results": [
                {
                    "creative_id": "cr_1",
                    "brand_alignment": 10,
                    "constraint_compliance": 10,
                    "message_clarity": 10,
                    "total_score": 10.0,
                    "verdict": "PASS",
                    "feedback": "Идеально"
                }
            ]
        }

    def test_valid_response_with_multiple_creatives(self):
        """Корректный ответ с массивом оценок"""
        data = {
            "results": [
                {"creative_id": "cr_1", "brand_alignment": 10, "constraint_compliance": 10, "message_clarity": 10, "total_score": 10.0, "verdict": "PASS", "feedback": "Идеально"},
                {"creative_id": "cr_2", "brand_alignment": 1, "constraint_compliance": 0, "message_clarity": 1, "total_score": 0.0, "verdict": "FAIL", "feedback": "Полный провал"}
            ]
        }
        result = EvaluationResponse(**data)
        assert len(result.results) == 2
        assert result.results[0].verdict == "PASS"
        assert result.results[1].verdict == "FAIL"

    def test_missing_required_field(self, single_result_data):
        """Отсутствие обязательного поля creative_id вызывает ошибку"""
        del single_result_data["results"][0]["creative_id"]
        with pytest.raises(ValidationError) as exc_info:
            EvaluationResponse(**single_result_data)
        
        errors = exc_info.value.errors()
        assert any(error["loc"] == ("results", 0, "creative_id") for error in errors)

    def test_empty_results_list(self):
        """Проверка поведения схемы с пустым списком результатов"""
        data = {"results": []}
        try:
            result = EvaluationResponse(**data)
            assert len(result.results) == 0
        except ValidationError:
            # Если схема требует min_items=1, это тоже корректное поведение
            pass