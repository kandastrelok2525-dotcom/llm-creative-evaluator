import pytest
from unittest.mock import patch, MagicMock
from openai import APIConnectionError
from pydantic import ValidationError
import json

from app.main import preprocess_raw_input, evaluate_creatives
from app.schemas import EvaluationResponse


class TestPreprocessRawInput:
    """Тесты для функции извлечения структуры из сырого текста"""

    @patch("app.main.OpenAI")
    def test_happy_path(self, mock_openai):
        """Успешное извлечение данных"""
        mock_client = MagicMock()
        mock_openai.return_value = mock_client
        
        mock_response = MagicMock()
        mock_response.choices[0].message.content = json.dumps({
            "brief": {"objective": "test", "target_audience": "developers"},
            "creatives": [
                {"creative_id": "1", "title": "Test Title", "description": "Test Desc"}
            ]
        })
        mock_client.chat.completions.create.return_value = mock_response

        brief, creatives = preprocess_raw_input("сырой бриф", "сырые креативы")
        
        assert brief["objective"] == "test"
        assert len(creatives) == 1
        assert creatives[0]["creative_id"] == "1"

    @patch("app.main.OpenAI")
    def test_handles_markdown_garbage(self, mock_openai):
        """Функция должна очищать markdown-обертки"""
        mock_client = MagicMock()
        mock_openai.return_value = mock_client
        
        mock_response = MagicMock()
        mock_response.choices[0].message.content = '```json\n{"brief": {}, "creatives": []}\n```'
        mock_client.chat.completions.create.return_value = mock_response

        brief, creatives = preprocess_raw_input("raw", "raw")
        
        assert isinstance(brief, dict)
        assert isinstance(creatives, list)

    @patch("app.main.OpenAI")
    def test_invalid_json_raises_value_error(self, mock_openai):
        """Если модель вернула невалидный JSON, должна падать понятная ошибка"""
        mock_client = MagicMock()
        mock_openai.return_value = mock_client
        
        mock_response = MagicMock()
        mock_response.choices[0].message.content = "Я чайник, а не JSON-машина."
        mock_client.chat.completions.create.return_value = mock_response

        with pytest.raises(ValueError) as exc_info:
            preprocess_raw_input("raw", "raw")
            
        assert "невалидный JSON" in str(exc_info.value)

    @patch("app.main.OpenAI")
    def test_empty_input(self, mock_openai):
        """Обработка пустых входных данных"""
        mock_client = MagicMock()
        mock_openai.return_value = mock_client
        
        mock_response = MagicMock()
        mock_response.choices[0].message.content = json.dumps({"brief": {}, "creatives": []})
        mock_client.chat.completions.create.return_value = mock_response

        brief, creatives = preprocess_raw_input("", "")
        assert isinstance(brief, dict)
        assert isinstance(creatives, list)


class TestEvaluateCreatives:
    """Тесты для основного пайплайна оценки"""

    @patch("app.main.OpenAI")
    def test_happy_path(self, mock_openai):
        """Успешная оценка и валидация ответа"""
        mock_client = MagicMock()
        mock_openai.return_value = mock_client
        
        valid_json = {
            "results": [{
                "creative_id": "cr_1",
                "brand_alignment": 10,
                "constraint_compliance": 10,
                "message_clarity": 10,
                "total_score": 10.0,
                "verdict": "PASS",
                "feedback": "Good"
            }]
        }
        mock_response = MagicMock()
        mock_response.choices[0].message.content = json.dumps(valid_json)
        mock_client.chat.completions.create.return_value = mock_response

        result = evaluate_creatives({"objective": "test"}, [{"id": "1"}])
        
        assert isinstance(result, EvaluationResponse)
        assert result.results[0].verdict == "PASS"
        assert result.results[0].total_score == 10.0

    @patch("app.main.OpenAI")
    def test_connection_error(self, mock_openai):
        """Проверка обработки обрыва связи с Ollama"""
        mock_client = MagicMock()
        mock_openai.return_value = mock_client
        
        # Мокаем именно APIConnectionError, который перехватывает наш код
        mock_client.chat.completions.create.side_effect = APIConnectionError(request=MagicMock())

        with pytest.raises(ConnectionError) as exc_info:
            evaluate_creatives({}, [])
            
        assert "Ollama" in str(exc_info.value)

    @patch("app.main.OpenAI")
    def test_llm_hallucination_raises_validation_error(self, mock_openai):
        """Если модель вернула JSON не той структуры, Pydantic ловит ошибку"""
        mock_client = MagicMock()
        mock_openai.return_value = mock_client
        
        mock_response = MagicMock()
        bad_json = {"results": [{"creative_id": "cr_1"}]}  # Нет обязательных полей
        mock_response.choices[0].message.content = json.dumps(bad_json)
        mock_client.chat.completions.create.return_value = mock_response

        with pytest.raises(ValueError) as exc_info:
            evaluate_creatives({}, [])
            
        assert "Ошибка валидации Pydantic" in str(exc_info.value)

    @patch("app.main.OpenAI")
    def test_timeout_handling(self, mock_openai):
        """Проверка обработки таймаута"""
        mock_client = MagicMock()
        mock_openai.return_value = mock_client
        mock_client.chat.completions.create.side_effect = TimeoutError("Request timeout")
        
        with pytest.raises(TimeoutError):
            evaluate_creatives({}, [])

    @patch("app.main.OpenAI")
    def test_empty_creatives_list(self, mock_openai):
        """Обработка пустого списка креативов"""
        mock_client = MagicMock()
        mock_openai.return_value = mock_client
        
        valid_json = {"results": []}
        mock_response = MagicMock()
        mock_response.choices[0].message.content = json.dumps(valid_json)
        mock_client.chat.completions.create.return_value = mock_response

        result = evaluate_creatives({"objective": "test"}, [])
        assert isinstance(result, EvaluationResponse)
        assert len(result.results) == 0