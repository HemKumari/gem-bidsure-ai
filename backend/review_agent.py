"""Coordinate read-only evidence tools for a bidder review."""
from evidence_triage import triage_findings
from verification import evaluate_requirements, expiry_findings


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

    findings = []
    if requirements and readable_pages:
        findings = evaluate_requirements(requirements, readable_pages, summarize=False)
        steps.append(f'Checked evidence for {len(findings)} approved requirements.')
        if any(finding['status'] == 'MISSING' for finding in findings):
            next_actions.append('Request or locate supporting evidence for requirements marked Missing.')
        if any(finding['status'] in ('NON-COMPLIANT', 'NEEDS MANUAL REVIEW') for finding in findings):
            next_actions.append('Review flagged requirements against their cited pages.')

    certificates = expiry_findings(readable_pages)
    if readable_pages:
        steps.append(f'Found {len(certificates)} declared expiry dates in the readable pages.')
    if any(certificate['status'] == 'EXPIRED' for certificate in certificates):
        next_actions.append('Confirm the flagged expiry dates and request current documents where applicable.')

    ai_note = triage_findings(findings)
    if ai_note:
        steps.append(ai_note)

    return {
        'steps': steps,
        'findings': findings,
        'certificate_checks': certificates,
        'next_actions': next_actions,
    }
