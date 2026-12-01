import io
import json
import unittest
from unittest.mock import patch
from urllib.error import URLError

from review_agent import review_bid


class ReviewAgentTests(unittest.TestCase):
    requirements = [{'description': 'RAM 16 GB', 'metric': 'RAM', 'threshold': 16, 'unit': 'GB'}]
    pages = [{'name': 'bid.pdf', 'page': 1, 'content': 'RAM: 8 GB\nExpiry date: 01/01/2020'}]

    @patch.dict('os.environ', {'LLM_API_KEY': 'mock-key', 'LLM_MODEL': '', 'LLM_BASE_URL': 'https://api.example.test/v1'})
    @patch('llm.urllib.request.urlopen')
    def test_model_prioritizes_expiry_without_receiving_document_text(self, open_url):
        open_url.return_value = io.BytesIO(json.dumps({
            'choices': [{'message': {'tool_calls': [
                {'type': 'function', 'function': {'name': 'check_expiry_dates', 'arguments': '{}'}}
            ]}}]
        }).encode())

        result = review_bid(self.requirements, self.pages)
        request = open_url.call_args.args[0]
        self.assertEqual(request.full_url, 'https://api.example.test/v1/chat/completions')
        payload = json.loads(request.data)
        self.assertEqual(payload['model'], 'gpt-4.1-mini')
        self.assertEqual(payload['tool_choice'], 'required')
        self.assertEqual(json.loads(payload['messages'][1]['content']), {
            'approved_requirements': 1, 'numerical_requirements': 1,
            'readable_pages': 1, 'unreadable_pages': 0,
        })
        self.assertEqual(result['findings'][0]['status'], 'NON-COMPLIANT')
        self.assertEqual(result['certificate_checks'][0]['status'], 'EXPIRED')
        self.assertTrue(result['next_actions'][0].startswith('Confirm the flagged expiry dates'))

    @patch.dict('os.environ', {'LLM_API_KEY': 'mock-key'})
    @patch('review_agent.chat_message', side_effect=URLError('unavailable'))
    def test_provider_error_falls_back_to_local_checks(self, chat):
        result = review_bid(self.requirements, self.pages)
        chat.assert_called_once()
        self.assertIn('Model planning unavailable. Used the default check order.', result['steps'])
        self.assertTrue(result['next_actions'][0].startswith('Review flagged requirements'))

    @patch.dict('os.environ', {'LLM_API_KEY': 'mock-key'})
    @patch('review_agent.chat_message')
    def test_skips_model_when_only_expiry_check_is_available(self, chat):
        result = review_bid([], self.pages)
        chat.assert_not_called()
        self.assertEqual(result['certificate_checks'][0]['status'], 'EXPIRED')
