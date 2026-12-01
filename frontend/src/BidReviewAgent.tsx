import React, { useState } from 'react';

type Evidence = { name: string; page: number; content: string };
type AgentResult = {
  steps: string[];
  findings: {
    requirement: string;
    status: string;
    explanation: string;
    category_prediction?: { category: string };
    evidence: Evidence[];
    ai_evidence?: { document: string; page: number; quote: string; question: string };
  }[];
  certificate_checks: {
    document: string;
    page: number;
    expiry_date: string;
    status: string;
  }[];
  next_actions: string[];
};

type Props = { analyze: () => Promise<AgentResult> };

export default function BidReviewAgent({ analyze }: Props) {
  const [result, setResult] = useState<AgentResult>();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  async function run() {
    setBusy(true);
    setError('');
    setResult(undefined);
    try {
      setResult(await analyze());
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Bid review failed.');
    } finally {
      setBusy(false);
    }
  }

  return <div aria-busy={busy}>
    <h3>Bid review agent</h3>
    <p>Check approved requirements and document expiry dates. An officer makes the final decision.</p>
    <button type="button" disabled={busy} onClick={run}>
      {busy ? 'Reviewing bid…' : 'Run bid review agent'}
    </button>
    {error && <p role="alert">{error}</p>}
    {result && <>
      <h4>Checks performed</h4>
      <ul>{result.steps.map(step => <li key={step}>{step}</li>)}</ul>
      {result.next_actions.length > 0 && <>
        <h4>Suggested follow-up</h4>
        <ul>{result.next_actions.map(action => <li key={action}>{action}</li>)}</ul>
      </>}
      {result.findings.map((finding, index) => <article key={index}>
        <h4>{finding.requirement}</h4>
        <strong>{finding.status}</strong>
        {finding.category_prediction && <p>Suggested category {finding.category_prediction.category}</p>}
        <p>{finding.explanation}</p>
        {finding.ai_evidence && <div>
          <h5>AI-highlighted evidence</h5>
          <p>{finding.ai_evidence.document} · page {finding.ai_evidence.page}</p>
          <blockquote>{finding.ai_evidence.quote}</blockquote>
          <p><strong>Suggested question</strong> {finding.ai_evidence.question}</p>
        </div>}
        {finding.evidence.map((page, pageIndex) => <details key={pageIndex}>
          <summary>{page.name} · page {page.page}</summary>
          <pre>{page.content}</pre>
        </details>)}
      </article>)}
      {result.certificate_checks.length > 0 && <>
        <h4>Declared expiry dates</h4>
        <p>Confirm issuer authenticity during review.</p>
        <ul>{result.certificate_checks.map((check, index) => <li key={index}>
          {check.document} · page {check.page} · {check.expiry_date} · {
            check.status === 'EXPIRED' ? 'Expired' : 'Expiry date not passed'
          }
        </li>)}</ul>
      </>}
    </>}
  </div>;
}
