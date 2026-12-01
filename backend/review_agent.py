"""Coordinate read-only evidence tools for a bidder review."""
import json
import os

from llm import chat_message
from verification import evaluate_requirements, expiry_findings


TOOL_DESCRIPTIONS = {
    'verify_requirements': 'Compare approved tender requirements with supporting bidder evidence.',
    'check_expiry_dates': 'Screen declared expiry dates found in readable bidder pages.',
}


def prioritize_checks(checks, counts):
    api_key = os.getenv('LLM_API_KEY')
    if not api_key or len(checks) < 2:
        return checks, None

    model = os.getenv('LLM_MODEL') or 'gpt-4.1-mini'
    payload = {
        'model': model,
        'messages': [
            {
                'role': 'system',
                'content': (
                    'Choose which bid review check to prioritize based on these aggregate counts. '
                    'Use exactly one tool call. Both checks will run; the first check gets priority '
                    'in the follow-up list. Favor requirement verification when numerical checks '
                    'are available, and consider expiry screening first '
                    'when some pages could not be read.'
                ),
            },
            {'role': 'user', 'content': json.dumps(counts)},
        ],
        'tools': [
            {
                'type': 'function',
                'function': {
                    'name': name,
                    'description': TOOL_DESCRIPTIONS[name],
                    'parameters': {'type': 'object', 'properties': {}, 'additionalProperties': False},
                },
            }
            for name in checks
        ],
        'tool_choice': 'required',
        'parallel_tool_calls': False,
    }
    try:
        calls = chat_message(api_key, payload, timeout=8)['tool_calls']
        (call,) = calls
        function = call['function']
        first = function['name']
        if first in checks and json.loads(function['arguments']) == {}:
            ordered = [first] + [name for name in checks if name != first]
            return ordered, f'Check order selected by {model}.'
    except (OSError, KeyError, IndexError, TypeError, ValueError):
        pass
    return checks, 'Model planning unavailable. Used the default check order.'


def review_bid(requirements, pages):
    readable_pages = [page for page in pages if page['content'].strip()]
    unreadable_count = len(pages) - len(readable_pages)
    steps = [
        f'Loaded {len(requirements)} approved requirements.',
        f'Found {len(readable_pages)} readable bidder pages out of {len(pages)}.',
    ]
    next_actions = []
    if not requirements:
        next_actions.append('Add or approve tender requirements to enable evidence verification.')
    if not pages:
        next_actions.append('Upload supporting PDFs for this bidder.')
    elif unreadable_count:
        next_actions.append(
            f'Check {unreadable_count} pages with no extracted text and upload readable copies if needed.'
        )

    checks = []
    if readable_pages:
        if requirements:
            checks.append('verify_requirements')
        checks.append('check_expiry_dates')

    checks, planning_note = prioritize_checks(checks, {
        'approved_requirements': len(requirements),
        'numerical_requirements': sum(
            bool(rule.get('metric')) and rule.get('threshold') is not None for rule in requirements
        ),
        'readable_pages': len(readable_pages),
        'unreadable_pages': unreadable_count,
    })
    if planning_note:
        steps.append(planning_note)

    findings = []
    certificates = []
    for check in checks:
        if check == 'verify_requirements':
            findings = evaluate_requirements(requirements, readable_pages, summarize=False)
            steps.append(f'Checked evidence for {len(findings)} approved requirements.')
            if any(finding['status'] == 'MISSING' for finding in findings):
                next_actions.append('Request or locate supporting evidence for requirements marked Missing.')
            if any(finding['status'] in ('NON-COMPLIANT', 'NEEDS MANUAL REVIEW') for finding in findings):
                next_actions.append('Review flagged requirements against their cited pages.')
        else:
            certificates = expiry_findings(readable_pages)
            steps.append(f'Found {len(certificates)} declared expiry dates in the readable pages.')
            if any(certificate['status'] == 'EXPIRED' for certificate in certificates):
                next_actions.append('Confirm the flagged expiry dates and request current documents where applicable.')

    return {
        'steps': steps,
        'findings': findings,
        'certificate_checks': certificates,
        'next_actions': next_actions,
    }
