import io
import json
import os
import unittest
from unittest.mock import patch
from urllib.error import URLError

from review_agent import review_bid


@patch.dict(os.environ, {
    'ENABLE_LLM_EVIDENCE_REVIEW': 'true', 'LLM_API_KEY': 'mock-key',
    'LLM_MODEL': '', 'LLM_BASE_URL': 'https://api.example.test/v1',
})
class ReviewAgentTests(unittest.TestCase):
    requirements = [
        {'description': 'ISO 9001 certificate'},
        {'description': 'Product warranty'},
        {'description': 'RAM 16 GB', 'metric': 'RAM', 'threshold': 16, 'unit': 'GB'},
    ]
    pages = [{
        'name': 'bid.pdf', 'page': 7,
        'content': 'ISO 9001 certificate submitted. Product warranty covers two years. RAM: 8 GB',
    }]

    @patch.dict(os.environ, {'LLM_EVIDENCE_TIMEOUT_SECONDS': '90'})
    @patch('llm.urllib.request.urlopen')
    def test_batches_manual_findings_and_validates_model_quotes(self, open_url):
        items = [
            {'id': 0, 'excerpt': 0, 'quote': 'ISO 9001 certificate submitted.',
             'question': 'Can you confirm the certificate scope?'},
            {'id': 1, 'excerpt': 0, 'quote': 'Product warranty covers five years.',
             'question': 'Can you check the warranty dates?'},
        ]
        open_url.return_value = io.BytesIO(json.dumps({
            'choices': [{'message': {'content': json.dumps({'items': items})}}],
        }).encode())
        result = review_bid(self.requirements, self.pages)
        open_url.assert_called_once()
        self.assertEqual(open_url.call_args.kwargs['timeout'], 90)
        payload = json.loads(open_url.call_args.args[0].data)
        self.assertEqual(payload['max_tokens'], 1800)
        self.assertEqual(payload['model'], 'gpt-4.1-mini')
        self.assertEqual(payload['response_format'], {'type': 'json_object'})
        self.assertEqual([item['id'] for item in json.loads(payload['messages'][1]['content'])], [0, 1])
        first, second, numeric = result['findings']
        self.assertEqual(first['status'], 'NEEDS MANUAL REVIEW')
        self.assertEqual(first['ai_evidence'], {
            'document': 'bid.pdf', 'page': 7, 'quote': 'ISO 9001 certificate submitted.',
            'question': 'Can you confirm the certificate scope?',
        })
        self.assertNotIn('ai_evidence', second)
        self.assertEqual(numeric['status'], 'NON-COMPLIANT')
        self.assertNotIn('ai_evidence', numeric)

    @patch.dict(os.environ, {'LLM_EVIDENCE_STRUCTURED_OUTPUT': 'true'})
    @patch('evidence_triage.chat_message', return_value={'content': '{"items":[]}'})
    def test_local_model_can_request_structured_output(self, chat):
        review_bid(self.requirements, self.pages)
        response_format = chat.call_args.args[1]['response_format']
        self.assertEqual(response_format['type'], 'json_schema')
        item = response_format['json_schema']['schema']['properties']['items']['items']
        self.assertEqual(item['required'], ['id', 'excerpt', 'quote', 'question'])

    @patch('evidence_triage.chat_message', side_effect=URLError('unavailable'))
    def test_provider_error_preserves_local_findings(self, chat):
        result = review_bid(self.requirements, self.pages)
        chat.assert_called_once()
        self.assertIn('AI evidence review unavailable. Local findings are available below.', result['steps'])
        self.assertEqual(len(result['findings']), 3)

    @patch('evidence_triage.chat_message')
    def test_skips_provider_without_manual_findings(self, chat):
        result = review_bid(self.requirements[-1:], self.pages)
        chat.assert_not_called()
        self.assertEqual(result['findings'][0]['status'], 'NON-COMPLIANT')

    @patch.dict(os.environ, {'ENABLE_LLM_EVIDENCE_REVIEW': 'false'})
    @patch('evidence_triage.chat_message')
    def test_skips_provider_without_excerpt_sharing_enabled(self, chat):
        review_bid(self.requirements, self.pages)
        chat.assert_not_called()
